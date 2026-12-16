from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import (
    User,
    Dialog,
    Message,
    Appeal,
    Notification,
    AnswerSource
)
from ..schemas import AIResult


class DataRepository:

    def __init__(self, db: Session):
        self.db = db

    # Управление транзакциями

    def begin_transaction(self) -> None:
        if not self.db.in_transaction():
            self.db.begin()

    def commit_transaction(self) -> None:
        self.db.commit()

    def rollback_transaction(self) -> None:
        self.db.rollback()

    # Общий метод сохранения объектов

    def _save(self, entity):
        self.db.add(entity)
        self.db.flush()
        return entity

    # Работа с пользователями

    def find_user(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def find_user_by_email(self, email: str) -> User | None:
        query = select(User).where(User.email == email)
        return self.db.scalar(query)

    def find_hrbp(self, user_id: int) -> int | None:
        user = self.find_user(user_id)

        if user is None or user.hrbp_id is None:
            return None

        hrbp = self.find_user(user.hrbp_id)

        if hrbp is None or hrbp.role != "hrbp":
            return None

        return hrbp.id

    # Работа с диалогами

    def save_dialog(
        self,
        user_id: int,
        question: str,
        result: AIResult
    ) -> tuple[int, int]:

        dialog = self._save(
            Dialog(user_id=user_id)
        )

        question_message = self._save(
            Message(
                dialog_id=dialog.id,
                sender_type="employee",
                content=question
            )
        )

        if (
            result.is_valid
            and result.answer
            and result.sources
        ):
            answer_message = self.save_message(
                dialog_id=dialog.id,
                sender_type="assistant",
                content=result.answer
            )

            for chunk_id in {
                source.chunk_id for source in result.sources
            }:
                self._save(
                    AnswerSource(
                        message_id=answer_message.id,
                        chunk_id=chunk_id
                    )
                )

        return dialog.id, question_message.id

    def save_message(
        self,
        dialog_id: int,
        sender_type: str,
        content: str
    ) -> Message:

        return self._save(
            Message(
                dialog_id=dialog_id,
                sender_type=sender_type,
                content=content
            )
        )

    # Работа с обращениями

    def save_appeal(
        self,
        dialog_id: int,
        question_message_id: int,
        hrbp_id: int
    ) -> int:

        appeal = self._save(
            Appeal(
                dialog_id=dialog_id,
                question_message_id=question_message_id,
                hrbp_id=hrbp_id,
                status="new"
            )
        )

        return appeal.id

    # Работа с уведомлениями

    def save_notification(
        self,
        appeal_id: int,
        hrbp_id: int,
        content: str
    ) -> int:

        notification = self._save(
            Notification(
                appeal_id=appeal_id,
                recipient_id=hrbp_id,
                content=content,
                is_read=False
            )
        )

        return notification.id
