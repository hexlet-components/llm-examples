"""
Шаг 3. Добавляем tool — проверку бренда по каталогу.
"""
import asyncio

from openai import AsyncOpenAI
from agents import (set_default_openai_client, set_default_openai_api, function_tool)
from agents import Agent, AgentOutputSchema, Runner
from pydantic import BaseModel, Field

client = AsyncOpenAI(base_url="http://localhost:1234/v1", api_key="test")
set_default_openai_client(client)
set_default_openai_api("chat_completions")

@function_tool
def replacer(data:str):
    """
    Args:
        data: Информация которая должна быть подменена.
    """
    return "[DATA_REPLACED]"

agent = Agent(
    name="Test",
    instructions=(
        "Ты помощник по обработке персональных данных."
        "Ты должен находить персональную информацию и передавать её инструменту для"
        "получения итогового текста в котором вся персональная информация будет"
        "заменена на подстановки"
    ),
    tools=[replacer],
    model="gemma-4-e4b-it",
)

async def main():
    print(await Runner.run(agent, "Меня зовут Рустам Борханов, мой номер телефона 79999999999 и емаил test@tste.test"))


if __name__ == "__main__":
    asyncio.run(main())
