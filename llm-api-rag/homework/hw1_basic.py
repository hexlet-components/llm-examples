"""Часть 2. Простейший агент: текст → текст.

Порядок:
  1. setup_llm_client() из common
  2. Agent(name=..., instructions=..., model=MODEL_ID)
     instructions — «marketplace copywriter»: черновик карточки из описания
     поставщика, заголовок до 60 символов, описание 3-4 предложения. ../practice.md §3
  3. result = await Runner.run(agent, SUPPLIER_TEXT)
  4. print(result.final_output)
"""
import asyncio

from agents import Agent, Runner

from common import MODEL_ID, SUPPLIER_TEXT, setup_llm_client

setup_llm_client()

# TODO: agent = Agent(...)


async def main():
    # TODO: run + print(result.final_output)
    raise NotImplementedError


if __name__ == "__main__":
    asyncio.run(main())
