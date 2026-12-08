"""Общий config и схемы для ДЗ.

Config LM Studio и данные уже подставлены. Твоя задача:
setup_llm_client, поля CardDraft, инструмент is_known_brand.
Подсказки — в docstring, решение — ../example/common.py.
"""
from openai import AsyncOpenAI
from agents import function_tool, set_default_openai_client, set_tracing_disabled
from pydantic import BaseModel, Field

BASE_URL = "http://localhost:1234/v1"
API_KEY = "lm-studio"
MODEL_ID = "gemma-4-e4b-it"  # подставь id из ответа /v1/models


def setup_llm_client() -> None:
    """Подключает OpenAI Agents SDK к локальному LM Studio."""
    client = AsyncOpenAI(base_url=BASE_URL, api_key=API_KEY)
    # TODO 1: сделать client default для агентов
    # TODO 2: переключить API на chat_completions (LM Studio не знает /v1/responses)
    #   from agents import set_default_openai_api
    # TODO 3: отключить tracing — иначе 401 на не-OpenAI ключе
    raise NotImplementedError("См. ../example/common.py и ../practice.md §2")


SUPPLIER_TEXT = """
Блендер погружной «МиксерПро 800». Мощность 800 Вт, питание от сети 220 В.
6 скоростей + турбо-режим. Металлическая ножка, съёмный венчик из нержавейки.
В комплекте: мерный стакан 700 мл. Длина кабеля 1.2 м. Цвет чёрный.
Гарантия 12 месяцев. Страна-производитель: Китай.
"""


class CardDraft(BaseModel):
    """Structured output карточки товара. Опиши 4 поля через Field(description=...).

    - title: str — заголовок до 60 символов
    - description: str — описание на 3-4 предложения
    - characteristics: dict[str, str] — словарь характеристик
    - benefits: list[str] — преимущества, default []
    """

    # TODO: поля здесь
    pass


BRAND_DB = {"bosch", "philips", "samsung", "xiaomi", "braun", "tdk"}


# TODO: инструмент is_known_brand
# - @function_tool
# - сигнатура: (name: str) -> bool
# - docstring с Args: — из него SDK строит описание инструмента для модели
# - тело: name.lower() in BRAND_DB
