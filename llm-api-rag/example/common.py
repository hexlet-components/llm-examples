"""Общий конфиг и схемы для всех шагов демо OpenAI Agents SDK.

В реальном проекте BASE_URL/API_KEY/MODEL_ID переедут
в pydantic-settings и .env. Здесь — константы, чтобы шаг 1-4 читались прозрачно.
"""
from openai import AsyncOpenAI
from agents import (
    function_tool,
    set_default_openai_api,
    set_default_openai_client,
    set_tracing_disabled,
)
from pydantic import BaseModel, Field

# Конфиг LM Studio. MODEL_ID нужно подставить из ответа /v1/models.
BASE_URL = "http://localhost:1234/v1"
API_KEY = "lm-studio"
MODEL_ID = "gemma-4-e4b-it"


def setup_llm_client() -> None:
    """Подключает OpenAI Agents SDK к локальному LM Studio."""
    client = AsyncOpenAI(base_url=BASE_URL, api_key=API_KEY)
    set_default_openai_client(client)
    # LM Studio (как Ollama / OpenRouter) говорит только на Chat Completions API.
    # По умолчанию SDK использует Responses API — модель не понимает формат запроса
    # и не возвращает JSON. Переключаем.
    set_default_openai_api("chat_completions")
    # Иначе SDK попытается слать трейсы на api.openai.com и упадёт с 401
    # на не-OpenAI ключе.
    set_tracing_disabled(True)


SUPPLIER_TEXT = """
Блендер погружной «МиксерПро 800». Мощность 800 Вт, питание от сети 220 В.
6 скоростей + турбо-режим. Металлическая ножка, съёмный венчик из нержавейки.
В комплекте: мерный стакан 700 мл. Длина кабеля 1.2 м. Цвет чёрный.
Гарантия 12 месяцев. Страна-производитель: Китай.
"""


class CardDraft(BaseModel):
    """Structured output карточки товара."""

    title: str = Field(description="Заголовок карточки, до 60 символов")
    description: str = Field(description="Описание на 3-4 предложения")
    characteristics: dict[str, str] = Field(
        description="Словарь характеристик: ключ-значение"
    )
    benefits: list[str] = Field(default_factory=list, description="Список преимуществ")


# Каталог брендов маркетплейса.
BRAND_DB = {"bosch", "philips", "samsung", "xiaomi", "braun", "tdk"}


@function_tool
def is_known_brand(name: str) -> bool:
    """Проверяет, есть ли бренд в каталоге маркетплейса.

    Args:
        name: название бренда, как написано в описании поставщика
    """
    return name.lower() in BRAND_DB
