"""Часть 5 (необязательная). Streaming: токены по мере генерации.

Порядок (../practice.md §6):
  1. result = Runner.run_streamed(agent, SUPPLIER_TEXT)  # без await!
  2. async for event in result.stream_events():
  3. ловить event.type == "raw_response_event" и
     data.type == "response.output_text.delta", печатать data.delta
     (end="", flush=True)
"""
import asyncio

from agents import Runner

from common import SUPPLIER_TEXT, setup_llm_client
from hw2_structured import agent  # переиспользуем агента из части 3

setup_llm_client()


async def main():
    # TODO: run_streamed + цикл по stream_events()
    raise NotImplementedError


if __name__ == "__main__":
    asyncio.run(main())
