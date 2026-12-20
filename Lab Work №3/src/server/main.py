from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from .database import Base, engine
from . import models
from .controllers.api_controller import router


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Подключение расширения pgvector
    with engine.begin() as connection:
        connection.execute(
            text("CREATE EXTENSION IF NOT EXISTS vector")
        )

    # Создание таблиц базы данных
    Base.metadata.create_all(bind=engine)

    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(
    title="Интеллектуальный HR-ассистент",
    description=(
        "Реализация варианта использования "
        "UC-02 [FR-02] Задать HR-вопрос"
    ),
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(router)


@app.get("/")
def root():

    return {
        "service": "HR Assistant",
        "status": "running"
    }
