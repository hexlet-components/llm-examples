"""
Шаг 2. Structured output через Pydantic.
"""
import asyncio

from openai import AsyncOpenAI
from agents import (set_default_openai_client, set_default_openai_api)
from agents import Agent, AgentOutputSchema, Runner
from pydantic import BaseModel, Field

client = AsyncOpenAI(base_url="http://localhost:1234/v1", api_key="test")
set_default_openai_client(client)
set_default_openai_api("chat_completions")

class StructuredOut(BaseModel):
    type: str = Field(description="Опиши одним словом тип данных")
    data: str = Field(description="Данные от пользователя")


agent = Agent(
    name="Test",
    instructions=(
        "Ты помощник позволяющий получить пользовательскую информацию из пользовательского ввода."
        "Возвращай только пользовательскую информацию в которой уверен более чем на 0.8"
        "Номера телефонов это номера передаваемые набором цифр, или слов обозначающих цифры. Номера телефонов как правило начинаются с 7, 8, 9"
    ),
    model="gemma-4-e4b-it",
    output_type=AgentOutputSchema(StructuredOut)
    
)

async def main():
    print("=== 1 Чистый тест ===")
    print(await Runner.run(agent, "Мой номер 7 999 999 99 99"))
    print("=== 2 Чистый тест ===")
    print(await Runner.run(agent, "Мой номер 8 999 999 99 99"))
    print("=== 3 без упоминания тест ===")
    print(await Runner.run(agent, "8 999 999 99 99"))
    print("=== 4 после 9 тест ===")
    print(await Runner.run(agent, "999 999 99 99"))
    print("=== 5 email не правильный тест ===")
    print(await Runner.run(agent, "test@test"))
    print("=== 6 email правильный тест ===")
    print(await Runner.run(agent, "test@test.test"))
    print("=== 7 короткий телефон ===")
    print(await Runner.run(agent, "999 99 99"))
    print("=== 8 очень короткий телефон ===")
    print(await Runner.run(agent, "99 99"))

    print("=== 9 очень короткий телефон словами ===")
    print(await Runner.run(agent, "восемь девять сотен девяносто девять девять сотен девяносто девять девяносто девять девяносто девять"))
    print("=== 10 очень короткий телефон словами ===")
    print(await Runner.run(agent, "девяносто девять девяносто девять"))


if __name__ == "__main__":
    asyncio.run(main())
