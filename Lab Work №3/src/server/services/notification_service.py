from ..repositories.data_repository import DataRepository
from ..schemas import AppealCreated


class NotificationService:

    def __init__(
        self,
        repository: DataRepository
    ):
        self.repository = repository

    def handle_event(
        self,
        event: AppealCreated
    ) -> None:

        content = (
            f"Поступило новое обращение сотрудника "
            f"№{event.appeal_id}."
        )

        self.repository.save_notification(
            appeal_id=event.appeal_id,
            hrbp_id=event.hrbp_id,
            content=content
        )
