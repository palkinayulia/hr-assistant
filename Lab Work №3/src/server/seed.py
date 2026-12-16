from sqlalchemy import select, text
from pwdlib import PasswordHash

from .database import Base, engine, SessionLocal
from .models import User, Document, DocumentChunk


password_hash = PasswordHash.recommended()


def seed():

    # Создание расширения pgvector и таблиц
    with engine.begin() as connection:
        connection.execute(
            text("CREATE EXTENSION IF NOT EXISTS vector")
        )

    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:

        try:
            # Создание HR-бизнес-партнера
            hrbp = db.scalar(
                select(User).where(
                    User.email == "hrbp@example.com"
                )
            )

            if hrbp is None:

                hrbp = User(
                    full_name="Тестовый HR-бизнес-партнер",
                    email="hrbp@example.com",
                    password_hash=password_hash.hash(
                        "TestHR123!"
                    ),
                    role="hrbp"
                )

                db.add(hrbp)
                db.flush()

            # Создание сотрудника
            employee = db.scalar(
                select(User).where(
                    User.email == "employee@example.com"
                )
            )

            if employee is None:

                employee = User(
                    full_name="Тестовый сотрудник",
                    email="employee@example.com",
                    password_hash=password_hash.hash(
                        "TestEmployee123!"
                    ),
                    role="employee",
                    hrbp_id=hrbp.id
                )

                db.add(employee)
                db.flush()

            # Создание администратора базы знаний
            admin = db.scalar(
                select(User).where(
                    User.email == "admin@example.com"
                )
            )

            if admin is None:

                admin = User(
                    full_name="Тестовый администратор",
                    email="admin@example.com",
                    password_hash=password_hash.hash(
                        "TestAdmin123!"
                    ),
                    role="admin"
                )

                db.add(admin)
                db.flush()

            # Создание документа базы знаний
            document = db.scalar(
                select(Document).where(
                    Document.source_url ==
                    "https://example.com/hr/vacation"
                )
            )

            if document is None:

                document = Document(
                    uploaded_by=admin.id,
                    title="Положение об отпусках",
                    source_url=(
                        "https://example.com/hr/vacation"
                    )
                )

                db.add(document)
                db.flush()

            # Создание фрагмента документа
            chunk = db.get(DocumentChunk, 1)

            if chunk is None:

                chunk = DocumentChunk(
                    id=1,
                    document_id=document.id,
                    content=(
                        "Для оформления отпуска необходимо "
                        "согласовать даты с руководителем "
                        "и подать заявление."
                    ),
                    embedding=[0.1] * 384
                )

                db.add(chunk)
                db.flush()

            # Синхронизация последовательности идентификаторов
            db.execute(text("""
                SELECT setval(
                    pg_get_serial_sequence(
                        'document_chunks', 'id'
                    ),
                    (SELECT MAX(id) FROM document_chunks)
                )
            """))

            db.commit()

            print("Тестовые данные успешно созданы.")
            print("Сотрудник:", employee.email)
            print("HR BP:", hrbp.email)
            print("Администратор:", admin.email)

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    seed()
