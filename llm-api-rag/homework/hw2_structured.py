"""Часть 3. Structured output через Pydantic.

Порядок (../practice.md §4):
  1. output_type=AgentOutputSchema(CardDraft, strict_json_schema=False)
     strict_json_schema=False обязателен: strict-режим запрещает
     additionalProperties, а characteristics: dict[str, str] под него не проходит.
  2. result.final_output — уже валидированный CardDraft
  3. print(draft.model_dump_json(indent=2))
"""
import asyncio

from agents import Agent, AgentOutputSchema, Runner

from common import CardDraft, MODEL_ID, SUPPLIER_TEXT, setup_llm_client

setup_llm_client()

# TODO: agent с output_type=AgentOutputSchema(CardDraft, strict_json_schema=False)


async def main():
    # TODO: run + model_dump_json(indent=2)
    raise NotImplementedError


if __name__ == "__main__":
    asyncio.run(main())
