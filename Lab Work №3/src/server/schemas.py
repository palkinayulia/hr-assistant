from typing import Literal

from pydantic import BaseModel, Field


# Запрос сотрудника
class QuestionRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000
    )


# Источник информации
class Source(BaseModel):
    chunk_id: int
    title: str
    url: str


# Результат обработки вопроса AI Service
class AIResult(BaseModel):
    answer: str | None = None

    sources: list[Source] = Field(
        default_factory=list
    )

    is_valid: bool


# Ответ серверного приложения
class QuestionResponse(BaseModel):
    dialog_id: int

    status: Literal[
        "answered",
        "escalated"
    ]

    answer: str

    sources: list[Source] = Field(
        default_factory=list
    )

    appeal_id: int | None = None


# Событие создания обращения
class AppealCreated(BaseModel):
    appeal_id: int
    hrbp_id: int

# Запрос на аутентификацию
class LoginRequest(BaseModel):
    email: str
    password: str


# Результат аутентификации
class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
