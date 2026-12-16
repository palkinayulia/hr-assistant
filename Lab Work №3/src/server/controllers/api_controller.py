import os

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import (
    LoginRequest,
    LoginResponse,
    QuestionRequest,
    QuestionResponse
)

from ..repositories.data_repository import DataRepository
from ..services.auth_service import AuthService
from ..services.dialog_service import DialogService
from ..services.appeal_service import AppealService
from ..services.notification_service import NotificationService
from ..domain.appeal_domain import AppealDomainService
from ..events.event_publisher import EventPublisher
from ..integrations.ai_client import MockAIClient, HttpAIClient


router = APIRouter()

security = HTTPBearer(auto_error=False)


@router.post(
    "/login",
    response_model=LoginResponse
)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):

    repository = DataRepository(db)

    auth_service = AuthService(
        repository,
        os.environ["JWT_SECRET_KEY"]
    )

    token = auth_service.login(
        request.email,
        request.password
    )

    if token is None:
        raise HTTPException(
            status_code=401,
            detail="Неверная электронная почта или пароль"
        )

    return LoginResponse(access_token=token)


@router.post(
    "/questions",
    response_model=QuestionResponse
)
def ask_question(
    request: QuestionRequest,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db)
):

    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Необходимо войти в систему"
        )

    repository = DataRepository(db)

    # Аутентификация пользователя
    auth_service = AuthService(
        repository,
        os.environ["JWT_SECRET_KEY"]
    )

    user = auth_service.authenticate(
        credentials.credentials
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Недействительный токен"
        )

    if user.role != "employee":
        raise HTTPException(
            status_code=403,
            detail="Недостаточно прав доступа"
        )

    # Подключение AI Service
    ai_service_url = os.getenv("AI_SERVICE_URL")

    if ai_service_url:
        ai_client = HttpAIClient(ai_service_url)
    else:
        ai_client = MockAIClient()

    # Настройка механизма событий
    event_publisher = EventPublisher()

    notification_service = NotificationService(
        repository
    )

    event_publisher.subscribe(
        notification_service.handle_event
    )

    # Создание прикладных сервисов
    appeal_service = AppealService(
        repository,
        event_publisher
    )

    appeal_domain = AppealDomainService()

    dialog_service = DialogService(
        repository=repository,
        ai_client=ai_client,
        appeal_service=appeal_service,
        appeal_domain=appeal_domain
    )

    # Выполнение сценария
    try:
        return dialog_service.process_question(
            user_id=user.id,
            question=request.question
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=502,
            detail="Сервис интеллектуальной обработки недоступен"
        ) from error
