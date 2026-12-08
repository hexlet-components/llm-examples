"""Шаг 2. Structured output через Pydantic.

Та же задача, но агент возвращает CardDraft-объект вместо свободного текста.
SDK сам строит JSON Schema из модели и парсит ответ.
"""
import asyncio

from agents import Agent, AgentOutputSchema, Runner

from common import MODEL_ID, SUPPLIER_TEXT, CardDraft, setup_llm_client

setup_llm_client()

structured_agent = Agent(
    name="Card Drafter Structured",
    instructions=(
        "Из описания поставщика сделай черновик карточки. "
        "Характеристики — как словарь ключ-значение. "
        "Преимущества — 3-5 буллетов."
    ),
    model=MODEL_ID,
    # strict_json_schema=False: характеристики — dict[str, str], а strict-режим
    # OpenAI запрещает additionalProperties. Локальным моделям строгий режим не нужен.
    output_type=AgentOutputSchema(CardDraft, strict_json_schema=False),
)


async def main():
    result = await Runner.run(structured_agent, SUPPLIER_TEXT)
    draft: CardDraft = result.final_output
    print(draft.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())
