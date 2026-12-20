from ..repositories.data_repository import DataRepository
from ..integrations.ai_client import AIClient
from ..domain.appeal_domain import AppealDomainService
from ..schemas import QuestionResponse

from .appeal_service import AppealService


class DialogService:

    ESCALATION_MESSAGE = (
        "Не удалось сформировать достоверный ответ. "
        "Ваш вопрос передан HR-бизнес-партнеру."
    )

    def __init__(
        self,
        repository: DataRepository,
        ai_client: AIClient,
        appeal_service: AppealService,
        appeal_domain: AppealDomainService
    ):
        self.repository = repository
        self.ai_client = ai_client
        self.appeal_service = appeal_service
        self.appeal_domain = appeal_domain

    def process_question(
        self,
        user_id: int,
        question: str
    ) -> QuestionResponse:

        question = question.strip()

        if not question:
            raise ValueError("Вопрос не может быть пустым")

        # Получение результата от AI Service
        result = self.ai_client.get_answer(question)

        # Проверка бизнес-правил
        requires_escalation = (
            self.appeal_domain.requires_escalation(result)
        )

        try:
            self.repository.begin_transaction()

            # Сохранение диалога
            dialog_id, question_message_id = (
                self.repository.save_dialog(
                    user_id=user_id,
                    question=question,
                    result=result,
                    requires_escalation=requires_escalation
                )
            )

            # Обработка необходимости эскалации
            appeal_id = self.appeal_service.handle_result(
                user_id=user_id,
                dialog_id=dialog_id,
                question_message_id=question_message_id,
                requires_escalation=requires_escalation
            )

            # Формирование результата
            if requires_escalation:

                self.repository.save_message(
                    dialog_id=dialog_id,
                    sender_type="assistant",
                    content=self.ESCALATION_MESSAGE
                )

                response = QuestionResponse(
                    dialog_id=dialog_id,
                    status="escalated",
                    answer=self.ESCALATION_MESSAGE,
                    sources=[],
                    appeal_id=appeal_id
                )

            else:

                response = QuestionResponse(
                    dialog_id=dialog_id,
                    status="answered",
                    answer=result.answer,
                    sources=result.sources,
                    appeal_id=None
                )

            self.repository.commit_transaction()

            return response

        except Exception:
            self.repository.rollback_transaction()
            raise
