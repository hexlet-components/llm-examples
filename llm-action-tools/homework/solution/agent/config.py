"""Модель из .env для openai-agents и demo-токены клиентов.

LLM — любой OpenAI-совместимый API: LM Studio (http://localhost:1234/v1)
или облако; меняются только переменные в .env.

trust_env=False отключает системный прокси для http-клиента: без этого
запрос к localhost может уйти в прокси и зависнуть.

setup_model() вызывается один раз при старте: подменяет клиент и модель
по умолчанию для всех агентов SDK.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent

for _candidate in (ROOT / ".env", ROOT.parent / ".env"):
    if _candidate.exists():
        load_dotenv(_candidate)
        break

TOKENS = {"anna": "u_1001", "boris": "u_2002"}


MODEL_NAME = ""


def setup_model() -> str:
    global MODEL_NAME
    base_url = os.environ.get("LLM_BASE_URL")
    model_name = os.environ.get("LLM_MODEL")
    if not base_url or not model_name:
        raise SystemExit(
            "Нет LLM_BASE_URL/LLM_MODEL: скопируйте .env.example в .env и заполните"
        )

    try:
        import httpx2 as httpx
    except ImportError:
        import httpx
    from agents import set_default_openai_client, set_tracing_disabled
    from openai import AsyncOpenAI

    client = AsyncOpenAI(
        base_url=base_url,
        api_key=os.environ.get("LLM_API_KEY", "none"),
        http_client=httpx.AsyncClient(trust_env=False, timeout=120),
    )
    set_default_openai_client(client, use_for_tracing=False)
    set_tracing_disabled(True)
    MODEL_NAME = model_name
    return model_name
