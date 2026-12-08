"""Часть 6 (опционально). Внешний API через .env.

Порядок (../practice.md §7):
  1. Создай .env по .env.example (ключ НЕ в коде)
  2. model — явный instance OpenAIChatCompletionsModel(model=..., openai_client=...),
     не строка: у составных имён (vendor/model) SDK падает с «Unknown prefix»
  3. В instructions продублируй схему JSON текстом: не-OpenAI providers не
     поддерживают strict-режим, имена полей надо требовать явно, запретить markdown
  4. Сравни с результатом локальной модели из hw2 — совпал ли?
"""
import asyncio

from agents import Agent, AgentOutputSchema, Runner, set_tracing_disabled
from agents.models.openai_chatcompletions import OpenAIChatCompletionsModel
from openai import AsyncOpenAI

from common import SUPPLIER_TEXT, CardDraft
from env_config import settings

# TODO: client + model + set_tracing_disabled(True)

# TODO: agent с instructions, где схема JSON описана текстом


async def main():
    # TODO: run + model_dump_json(indent=2)
    raise NotImplementedError


if __name__ == "__main__":
    asyncio.run(main())
