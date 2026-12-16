from typing import Protocol

import httpx

from ..schemas import AIResult, Source


# Общий интерфейс взаимодействия с AI Service

class AIClient(Protocol):

    def get_answer(self, question: str) -> AIResult:
        ...


# Реальное взаимодействие с AI Service

class HttpAIClient:

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def get_answer(self, question: str) -> AIResult:

        response = httpx.post(
            f"{self.base_url}/answer",
            json={"question": question},
            timeout=10.0
        )

        response.raise_for_status()

        return AIResult.model_validate(
            response.json()
        )


# Тестовая реализация AI Service

class MockAIClient:

    def get_answer(self, question: str) -> AIResult:

        normalized_question = question.lower().strip()

        if "отпуск" in normalized_question:
            return AIResult(
                answer=(
                    "Для оформления отпуска необходимо "
                    "согласовать даты с руководителем "
                    "и подать заявление."
                ),
                sources=[
                    Source(
                        chunk_id=1,
                        title="Положение об отпусках",
                        url="https://example.com/hr/vacation"
                    )
                ],
                is_valid=True
            )

        return AIResult(
            answer=None,
            sources=[],
            is_valid=False
        )
