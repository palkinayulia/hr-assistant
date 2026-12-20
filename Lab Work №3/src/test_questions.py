import pytest

from fastapi.testclient import TestClient
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from src.server.main import app
from src.server.database import engine, get_db
from src.server.models import (
    Dialog,
    Message,
    Appeal,
    Notification,
    AnswerSource
)
from src.server.services.notification_service import (
    NotificationService
)


@pytest.fixture
def test_context():

    connection = engine.connect()
    transaction = connection.begin()

    db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False
    )

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(
            app,
            raise_server_exceptions=False
        )

        yield client, db

    finally:
        app.dependency_overrides.pop(get_db, None)
        db.close()

        if transaction.is_active:
            transaction.rollback()

        connection.close()


def login_as(client, email, password):

    response = client.post(
        "/login",
        json={
            "email": email,
            "password": password
        }
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


# Тест 1. Получение достоверного ответа

def test_successful_answer(test_context):

    client, db = test_context

    headers = login_as(
        client,
        "employee@example.com",
        "TestEmployee123!"
    )

    response = client.post(
        "/questions",
        headers=headers,
        json={
            "question": "Как оформить отпуск?"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "answered"
    assert data["answer"]
    assert len(data["sources"]) > 0
    assert data["appeal_id"] is None

    dialog = db.get(Dialog, data["dialog_id"])

    assert dialog is not None

    messages = db.scalars(
        select(Message).where(
            Message.dialog_id == dialog.id
        )
    ).all()

    assert len(messages) == 2

    answer_message = next(
        message for message in messages
        if message.sender_type == "assistant"
    )

    sources = db.scalars(
        select(AnswerSource).where(
            AnswerSource.message_id == answer_message.id
        )
    ).all()

    assert len(sources) > 0

    appeal = db.scalar(
        select(Appeal).where(
            Appeal.dialog_id == dialog.id
        )
    )

    assert appeal is None


# Тест 2. Передача обращения HR BP

def test_appeal_creation(test_context):

    client, db = test_context

    headers = login_as(
        client,
        "employee@example.com",
        "TestEmployee123!"
    )

    response = client.post(
        "/questions",
        headers=headers,
        json={
            "question": "Как изменить условия трудового договора?"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "escalated"
    assert data["appeal_id"] is not None
    assert data["sources"] == []

    appeal = db.get(Appeal, data["appeal_id"])

    assert appeal is not None
    assert appeal.status == "new"
    assert appeal.dialog_id == data["dialog_id"]

    notification = db.scalar(
        select(Notification).where(
            Notification.appeal_id == appeal.id
        )
    )

    assert notification is not None
    assert notification.recipient_id == appeal.hrbp_id
    assert notification.is_read is False


# Тест 3. Запрос без авторизации

def test_unauthorized_request(test_context):

    client, db = test_context

    response = client.post(
        "/questions",
        json={
            "question": "Как оформить отпуск?"
        }
    )

    assert response.status_code == 401


# Тест 4. Проверка роли пользователя

def test_forbidden_role(test_context):

    client, db = test_context

    headers = login_as(
        client,
        "hrbp@example.com",
        "TestHR123!"
    )

    response = client.post(
        "/questions",
        headers=headers,
        json={
            "question": "Как оформить отпуск?"
        }
    )

    assert response.status_code == 403


# Тест 5. Откат транзакции при ошибке

def test_transaction_rollback(test_context, monkeypatch):

    client, db = test_context

    headers = login_as(
        client,
        "employee@example.com",
        "TestEmployee123!"
    )

    models = [
        Dialog,
        Message,
        Appeal,
        Notification
    ]

    def count_records(model):
        return db.scalar(
            select(func.count()).select_from(model)
        )

    before = [
        count_records(model)
        for model in models
    ]

    def failed_notification(self, event):
        raise RuntimeError(
            "Тестовая ошибка создания уведомления"
        )

    monkeypatch.setattr(
        NotificationService,
        "handle_event",
        failed_notification
    )

    response = client.post(
        "/questions",
        headers=headers,
        json={
            "question": "Нестандартный HR-вопрос"
        }
    )

    assert response.status_code == 500

    after = [
        count_records(model)
        for model in models
    ]

    assert before == after