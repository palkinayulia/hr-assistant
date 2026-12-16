from typing import Callable

from ..schemas import AppealCreated


class EventPublisher:

    def __init__(self):
        self._handlers: list[
            Callable[[AppealCreated], None]
        ] = []

    def subscribe(
        self,
        handler: Callable[[AppealCreated], None]
    ) -> None:

        self._handlers.append(handler)

    def publish(
        self,
        event: AppealCreated
    ) -> None:

        for handler in self._handlers:
            handler(event)
