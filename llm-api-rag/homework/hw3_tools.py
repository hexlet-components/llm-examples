"""Часть 4. Tool: проверка бренда по каталогу.

Порядок (../practice.md §5):
  1. tools=[is_known_brand] из common
  2. instructions: перед генерацией проверить бренд через is_known_brand;
     если найден — добавить в начало описания пометку «Официальный бренд»
  3. после запуска: пройтись по result.new_items и напечатать tool_call_item

Эксперимент: замени в SUPPLIER_TEXT «МиксерПро» на «philips»
и перезапусти. Вызвала ли модель инструмент до генерации? Появилась ли пометка?
"""
import asyncio

from agents import Agent, AgentOutputSchema, Runner

from common import CardDraft, MODEL_ID, SUPPLIER_TEXT, is_known_brand, setup_llm_client

setup_llm_client()

# TODO: agent с tools=[is_known_brand] и output_type как в hw2


async def main():
    # TODO: run, печать draft.model_dump_json(indent=2)
    # TODO: печать tool_call_item из result.new_items
    raise NotImplementedError


if __name__ == "__main__":
    asyncio.run(main())
