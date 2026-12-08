"""Шаг 1. Простейший агент: текст → текст.

Подключаемся к LM Studio, создаём агента-копирайтера, печатаем черновик.
"""
import asyncio

from agents import Agent, Runner

from common import MODEL_ID, SUPPLIER_TEXT, setup_llm_client

setup_llm_client()

agent = Agent(
    name="Card Drafter",
    instructions=(
        "Ты — копирайтер маркетплейса. Из описания поставщика сделай черновик "
        "карточки товара: короткий заголовок (до 60 символов) и описание на "
        "3-4 предложения, продающее, без воды. Только на русском."
    ),
    model=MODEL_ID,
)


async def main():
    result = await Runner.run(agent, SUPPLIER_TEXT)
    print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
