"""Общий конфиг и схемы для всех шагов демо.

Это заготовка. Заполни TODO по подсказкам, сверься с ../practice.md
и ../example/common.py. Конфиг и данные уже подставлены — твоя задача
описать схему CardDraft и реализовать функцию is_known_brand.
"""
from openai import AsyncOpenAI
from agents import function_tool, set_default_openai_client, set_tracing_disabled
from pydantic import BaseModel, Field

# Конфиг LM Studio. MODEL_ID нужно подставить из ответа /v1/models.
BASE_URL = "http://localhost:1234/v1"
API_KEY = "lm-studio"
MODEL_ID = "gemma-4-e4b-it"


def setup_llm_client() -> None:
    """Подключает OpenAI Agents SDK к локальному LM Studio."""
    client = AsyncOpenAI(base_url=BASE_URL, api_key=API_KEY)
    # TODO: сделать client дефолтным для агентов через set_default_openai_client(...)
    # TODO: отключить трейсинг через set_tracing_disabled(True),
    #       иначе SDK упадёт с 401 при попытке отправить спаны на api.openai.com.
    raise NotImplementedError(
        "Заполни TODO в common.py:setup_llm_client. См. ../example/common.py"
    )


SUPPLIER_TEXT = """
Блендер погружной «МиксерПро 800». Мощность 800 Вт, питание от сети 220 В.
6 скоростей + турбо-режим. Металлическая ножка, съёмный венчик из нержавейки.
В комплекте: мерный стакан 700 мл. Длина кабеля 1.2 м. Цвет чёрный.
Гарантия 12 месяцев. Страна-производитель: Китай.
"""


class CardDraft(BaseModel):
    """Structured output карточки товара.

    Опиши четыре поля:
      - title: str — заголовок до 60 символов
      - description: str — описание на 3-4 предложения
      - characteristics: dict[str, str] — словарь характеристик
      - benefits: list[str] — список преимуществ (с дефолтом [])

    Каждое поле — через Field(description="..."), как в примере.
    """

    # TODO: опиши поля здесь
    # title: str = Field(description="...")
    # ...


# Каталог брендов маркетплейса.
BRAND_DB = {"bosch", "philips", "samsung", "xiaomi", "braun", "tdk"}


# TODO: декорированная функция-инструмент is_known_brand
# Требования:
#   - декоратор @function_tool из agents (уже импортирован выше)
#   - сигнатура: def is_known_brand(name: str) -> bool
#   - docstring нужен: из него SDK берёт описание инструмента для модели
#   - тело: вернуть name.lower() in BRAND_DB
