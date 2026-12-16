from sqlalchemy import (
    BigInteger,
    String,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    CheckConstraint,
    func
)
from sqlalchemy.orm import Mapped, mapped_column
from pgvector.sqlalchemy import Vector

from .database import Base


# 1. Пользователи
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True
    )

    full_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )

    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    role: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    hrbp_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.id"),
        nullable=True
    )

    __table_args__ = (
        CheckConstraint(
            "role IN ('employee', 'hrbp', 'admin')",
            name="check_user_role"
        ),
    )


# 2. Диалоги
class Dialog(Base):
    __tablename__ = "dialogs"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id"),
        nullable=False
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )


# 3. Сообщения
class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True
    )

    dialog_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("dialogs.id"),
        nullable=False
    )

    sender_type: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "sender_type IN ('employee', 'assistant')",
            name="check_sender_type"
        ),
    )


# 4. Обращения к HR-бизнес-партнеру
class Appeal(Base):
    __tablename__ = "appeals"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True
    )

    dialog_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("dialogs.id"),
        nullable=False
    )

    question_message_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("messages.id"),
        unique=True,
        nullable=False
    )

    hrbp_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id"),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="new",
        nullable=False
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('new', 'in_progress', 'closed')",
            name="check_appeal_status"
        ),
    )


# 5. Уведомления
class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True
    )

    appeal_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("appeals.id"),
        unique=True,
        nullable=False
    )

    recipient_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id"),
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    is_read: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )


# 6. Документы базы знаний
class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True
    )

    uploaded_by: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id"),
        nullable=False
    )

    title: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    source_url: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    updated_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )


# 7. Фрагменты документов
class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True
    )

    document_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("documents.id"),
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    embedding = mapped_column(
        Vector(), nullable=False
    )


# 8. Источники ответов
class AnswerSource(Base):
    __tablename__ = "answer_sources"

    message_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("messages.id"),
        primary_key=True
    )

    chunk_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("document_chunks.id"),
        primary_key=True
    )


# 9. Оценки ответов
class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True
    )

    message_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("messages.id"),
        unique=True,
        nullable=False
    )

    is_helpful: Mapped[bool] = mapped_column(
        Boolean, nullable=False
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
