"""MCP Billing: списания и исполнение смены тарифа.

execute_tariff_change — инструмент действия на стороне бизнес-системы.
Его вызывает только код оркестратора (после «да» пользователя, с
idempotency key); в видимом наборе LLM его нет. Сервер держит свои
лимиты независимо от оркестратора: исчерпан дневной лимит — штатный
отказ daily_limit, который оркестратор обрабатывает как бизнес-правило.
"""
from __future__ import annotations

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.shared.exceptions import MCPError
from mcp.types import INTERNAL_ERROR

from server_auth import make_mcp_server
from servers import store

billing = make_mcp_server(
    "billing",
    instructions="Списания и исполнение операций. Субъект определяется токеном вызова.",
)


def _subject() -> str:
    at = get_access_token()
    assert at is not None, "инструмент вызван без аутентифицированного токена"
    return at.subject


@billing.tool()
def list_my_charges(limit: int = 3) -> dict:
    """Последние списания вызывающего абонента: месяц и строки счёта."""
    sub = _subject()
    months = store.charges(sub)[-limit:]
    return {"subscriber_id": sub, "months": months}


@billing.tool()
def execute_tariff_change(tariff: str, idempotency_key: str) -> dict:
    """Исполнить смену тарифа для субъекта токена вызова.

    Идемпотентна по idempotency_key: повторный вызов с тем же ключом не
    исполняет операцию второй раз. Тариф должен существовать и не быть
    архивным. Инструмент вызывается кодом оркестратора, не моделью.
    """
    sub = _subject()
    if tariff not in store.TARIFFS:
        return {"error": "unknown_tariff", "available": sorted(store.TARIFFS)}
    if store.TARIFFS[tariff]["description"].startswith("архивный"):
        return {"error": "tariff_not_available", "tariff": tariff}
    result = store.apply_tariff_change(sub=sub, new_tariff=tariff, idempotency_key=idempotency_key)
    result.setdefault("outcome", "executed")
    return result
