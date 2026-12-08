"""Шаг 3. Добавляем tool — проверку бренда по каталогу.

Агент сначала вызывает is_known_brand, видит результат, потом генерирует
карточку. Это и есть агентский цикл: модель → tool → модель → финальный ответ.
"""
import asyncio

from agents import Agent, AgentOutputSchema, Runner

from common import MODEL_ID, SUPPLIER_TEXT, CardDraft, is_known_brand, setup_llm_client

setup_llm_client()

tooled_agent = Agent(
    name="Card Drafter Tooled",
    instructions=(
        "Из описания поставщика сделай черновик карточки. "
        "Перед генерацией проверь через is_known_brand, есть ли бренд в каталоге. "
        "Если да — добавь в начало описания пометку «Официальный бренд»."
    ),
    model=MODEL_ID,
    tools=[is_known_brand],
    # strict_json_schema=False: характеристики — dict[str, str], а strict-режим
    # OpenAI запрещает additionalProperties. Локальным моделям строгий режим не нужен.
    output_type=AgentOutputSchema(CardDraft, strict_json_schema=False),
)


async def main():
    result = await Runner.run(tooled_agent, SUPPLIER_TEXT)
    draft: CardDraft = result.final_output
    print(draft.model_dump_json(indent=2))

    # Инспекция: сколько было вызовов инструментов.
    print("\n--- tool calls ---")
    for item in result.new_items:
        if item.type == "tool_call_item":
            print(item.raw_item)


if __name__ == "__main__":
    asyncio.run(main())
