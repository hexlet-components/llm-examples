"""Шаг 5. Внешний API через .env.

Тот же structured_agent, что в шаге 2, но модель внешняя (OpenRouter
по умолчанию), ключ и base_url — в .env через pydantic-settings.

Два отличия от LM Studio-шагов 1-4:
  1. Конфиг (ключ, base_url, модель) — в .env, через pydantic-settings.
     В коде никаких секретов; .env в .gitignore.
  2. Модель передаётся в Agent явно как OpenAIChatCompletionsModel, а не строкой.
     Иначе SDK пытается разобрать префикс 'google/' как имя провайдера и падает
     с 'Unknown prefix'. Это общий момент для OpenAI-compatible провайдеров
     с составными именами моделей (OpenRouter, Together, Anyscale, и т.д.).

Запуск:
  1. Скопируй .env.example в .env, впиши свой OpenRouter API key
  2. python step5_external.py
"""
import asyncio

from agents import Agent, AgentOutputSchema, Runner, set_tracing_disabled
from agents.models.openai_chatcompletions import OpenAIChatCompletionsModel
from openai import AsyncOpenAI

from common import SUPPLIER_TEXT, CardDraft
from env_config import settings

# 1. Внешний OpenAI-compatible клиент.
client = AsyncOpenAI(base_url=settings.base_url, api_key=settings.api_key)

# 2. Явно собираем модель: client + model_name. Никакого авто-резолва префиксов.
model = OpenAIChatCompletionsModel(model=settings.model, openai_client=client)

# 3. Трейсинг отключаем — иначе SDK попытается слать спаны на api.openai.com
#    и упадёт с 401 при не-OpenAI ключе.
set_tracing_disabled(True)

structured_agent = Agent(
    name="Card Drafter External",
    instructions=(
        "Сделай черновик карточки товара из описания поставщика. "
        "Верни СТРОГО JSON с этими полями и никаких других:\n"
        "- title (string): заголовок до 60 символов\n"
        "- description (string): описание на 3-4 предложения\n"
        "- characteristics (object): характеристики как {ключ: значение}\n"
        "- benefits (array of string): 3-5 преимуществ\n"
        "Никакого markdown-обрамления, только валидный JSON."
    ),
    model=model,
    output_type=AgentOutputSchema(CardDraft, strict_json_schema=False),
)


async def main():
    result = await Runner.run(structured_agent, SUPPLIER_TEXT)
    draft: CardDraft = result.final_output
    print(draft.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())
