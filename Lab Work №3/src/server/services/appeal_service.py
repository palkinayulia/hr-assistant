from ..repositories.data_repository import DataRepository
from ..events.event_publisher import EventPublisher
from ..schemas import AppealCreated


class AppealService:

    def __init__(
        self,
        repository: DataRepository,
        event_publisher: EventPublisher
    ):
        self.repository = repository
        self.event_publisher = event_publisher

    def handle_result(
        self,
        user_id: int,
        dialog_id: int,
        question_message_id: int,
        requires_escalation: bool
    ) -> int | None:

        if not requires_escalation:
            return None

        hrbp_id = self.repository.find_hrbp(user_id)

        if hrbp_id is None:
            raise ValueError(
                "За сотрудником не закреплен HR-бизнес-партнер"
            )

        appeal_id = self.repository.save_appeal(
            dialog_id=dialog_id,
            question_message_id=question_message_id,
            hrbp_id=hrbp_id
        )

        event = AppealCreated(
            appeal_id=appeal_id,
            hrbp_id=hrbp_id
        )

        self.event_publisher.publish(event)

        return appeal_id
