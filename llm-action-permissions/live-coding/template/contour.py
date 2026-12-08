"""Контур демо: один процесс, все сервисы занятия.

    python contour.py          # поднять контур на 127.0.0.1:9000

Что внутри (в проде — отдельные процессы и машины, здесь один процесс
для запуска на вебинаре и дома):

  /token, /jwks.json           demo-issuer (issuer.py)
  /crm/mcp                     MCP CRM (servers/crm.py)         resource: .../crm
  /billing/mcp                 MCP Billing (servers/billing.py) resource: .../billing
  /kb/mcp                      MCP KB (servers/kb.py)           resource: .../kb
  /guardrail/check             guardrail-сервис (guardrail.py)
  /admin/reset, /admin/billing-quota   стендовые команды

Каждый MCP-сервер проверяет Bearer сам: 401 с WWW-Authenticate и
resource_metadata ставит middleware SDK по настройкам server_auth.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from agent import config
from guardrail import guardrail_app
from issuer import jwks_endpoint, token_endpoint
from servers import billing, crm, kb, store


async def admin_reset(request: Request) -> JSONResponse:
    """Стенд: вернуть данные абонентов и счётчики в исходное состояние."""
    store.reset()
    return JSONResponse({"ok": True})


async def admin_billing_quota(request: Request) -> JSONResponse:
    """Стенд: выставить остаток дневного лимита смен тарифа абоненту."""
    body = await request.json()
    store.set_daily_quota(body.get("sub", ""), int(body.get("remaining", 0)))
    return JSONResponse({"ok": True, "remaining": int(body.get("remaining", 0))})


async def health(request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok"})


@asynccontextmanager
async def lifespan(app):
    """Session managers обязаны жить в event loop сервера (uvicorn)."""
    managers = [s.session_manager.run() for s in (crm.crm, billing.billing, kb.kb)]
    for m in managers:
        await m.__aenter__()
    try:
        yield
    finally:
        for m in managers:
            await m.__aexit__(None, None, None)


def build_app() -> Starlette:
    return Starlette(
        routes=[
            Route("/health", health, methods=["GET"]),
            Route("/admin/reset", admin_reset, methods=["POST"]),
            Route("/admin/billing-quota", admin_billing_quota, methods=["POST"]),
            Route("/token", token_endpoint, methods=["POST"]),
            Route("/jwks.json", jwks_endpoint, methods=["GET"]),
            Mount("/guardrail", app=guardrail_app()),
            Mount("/crm", app=crm.crm.streamable_http_app()),
            Mount("/billing", app=billing.billing.streamable_http_app()),
            Mount("/kb", app=kb.kb.streamable_http_app()),
        ],
        lifespan=lifespan,
    )


if __name__ == "__main__":
    uvicorn.run(
        build_app(),
        host=config.CONTOUR_HOST,
        port=config.CONTOUR_PORT,
        log_level="warning",
    )
