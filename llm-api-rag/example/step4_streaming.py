"""Шаг 4. Streaming — токены печатаются по мере генерации.

Обрати внимание: при structured output + streaming финальный объект
собирается только в конце потока. Промежуточные дельты — битый JSON,
не пытайся их парсить.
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
    output_type=AgentOutputSchema(CardDraft, strict_json_schema=False),
)


async def main():
    result = Runner.run_streamed(structured_agent, SUPPLIER_TEXT)
    async for event in result.stream_events():
        # В chat_completions режиме SDK нормализует чанки в Responses-API-событии.
        # Берём только response.output_text.delta — токены финального ответа.
        # Reasoning-дельты (response.reasoning_summary_text.delta) пропускаем.
        if event.type == "raw_response_event":
            data = event.data
            if getattr(data, "type", None) == "response.output_text.delta":
                print(data.delta, end="", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
