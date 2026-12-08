"""Конфигурация стенда: пользователи, адреса контура, LLM.

LLM — любой OpenAI-совместимый API: LM Studio (http://localhost:1234/v1)
или облако; меняются только переменные в .env.

trust_env=False отключает системный прокси для http-клиентов: без этого
запрос к 127.0.0.1 может уйти в прокси и получить 502 или зависнуть.
Касается и LLM-клиента, и MCP-клиента, и guardrail-клиента.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


def _load_env() -> None:
    for candidate in (ROOT / ".env", ROOT.parent / ".env"):
        if candidate.exists():
            load_dotenv(candidate)
            break


_load_env()

CONTOUR_HOST = "127.0.0.1"
CONTOUR_PORT = int(os.environ.get("CONTOUR_PORT", "9000"))
CONTOUR_URL = f"http://{CONTOUR_HOST}:{CONTOUR_PORT}"
ISSUER_URL = CONTOUR_URL  # издатель живёт в контуре демо

TOKEN_TTL_SEC = int(os.environ.get("TOKEN_TTL_SEC", "3600"))
BUDGET_RUB = float(os.environ.get("BUDGET_RUB", "50"))
LLM_PRICE_RUB_PER_1M = float(os.environ.get("LLM_PRICE_RUB_PER_1M", "60"))

# Ресурсы MCP-серверов (RFC 8707): canonical URI конкретного сервера.
RESOURCES = {
    "crm": f"{CONTOUR_URL}/crm",
    "billing": f"{CONTOUR_URL}/billing",
    "kb": f"{CONTOUR_URL}/kb",
}


@dataclass
class User:
    name: str
    sub: str
    role: str
    scopes: list[str] = field(default_factory=list)


USERS: dict[str, User] = {
    "anna": User("anna", "u_4f2a", "client", ["tariffs:read", "tariffs:write", "charges:read"]),
    "boris": User("boris", "u_9b1c", "client", ["tariffs:read", "charges:read"]),
    "olga": User("olga", "u_op7", "operator", ["tariffs:read", "charges:read", "support:read"]),
}

MODEL_NAME = ""


def setup_model() -> str:
    """Подключение LLM: подменяет клиент и модель по умолчанию для SDK."""
    global MODEL_NAME
    base_url = os.environ.get("LLM_BASE_URL")
    model_name = os.environ.get("LLM_MODEL")
    if not base_url or not model_name:
        raise SystemExit("Нет LLM_BASE_URL/LLM_MODEL: скопируйте .env.example в .env и заполните")

    try:
        import httpx2 as httpx
    except ImportError:
        import httpx
    from agents import set_default_openai_api, set_default_openai_client, set_tracing_disabled
    from openai import AsyncOpenAI

    client = AsyncOpenAI(
        base_url=base_url,
        api_key=os.environ.get("LLM_API_KEY", "none"),
        http_client=httpx.AsyncClient(trust_env=False, timeout=180),
    )
    set_default_openai_client(client, use_for_tracing=False)
    set_default_openai_api("chat_completions")
    set_tracing_disabled(True)
    MODEL_NAME = model_name
    return model_name
