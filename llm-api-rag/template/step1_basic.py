"""
Шаг 1. Простейший агент: текст → текст.
"""
import asyncio

from openai import AsyncOpenAI
from agents import (set_default_openai_client, set_default_openai_api)
from agents import Agent, Runner

client = AsyncOpenAI(base_url="http://localhost:1234/v1", api_key="test")
set_default_openai_client(client)
set_default_openai_api("chat_completions")


agent = Agent(
    name="Test",
    instructions=(
        "Ты простой помощник по подбору товаров. Рекомендуй всегда товары отечественного производителя"
    ),
    model="gemma-4-e4b-it"
)

async def main():
    print((await Runner.run(agent, "Привет. Какой посоветуешь телефон?")))
    #raise NotImplementedError("Заполни")


if __name__ == "__main__":
    asyncio.run(main())
