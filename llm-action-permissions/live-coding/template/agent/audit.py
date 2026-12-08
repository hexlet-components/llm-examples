"""Аудит: append-only журнал audit.jsonl.

Каждый исход контура записывается отдельной строкой. Новые виды записей
этого занятия: отказ в допуске (какой барьер, какая причина), verdikt
guardrail, перевыпуск токена, исчерпание лимитов и бюджета. По журналу
восстанавливается «кто пытался и что» — в том числе неуспешные попытки.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

AUDIT_FILE = Path(__file__).resolve().parent.parent / "audit.jsonl"

OUTCOMES = (
    "executed",
    "duplicate_suppressed",
    "rejected_by_user",
    "rejected_by_contract",
    "expired",
    "escalated",
    "denied",               # барьер 1 или 2: причина в detail
    "guardrail_unsafe",     # вход или выход признан небезопасным
    "guardrail_degraded",   # сервис недоступен, чтение продолжено
    "token_refreshed",      # 401 → перевыпуск токена, повтор
    "server_limit",         # 403-подобный отказ бизнес-системы (daily_limit)
    "budget_exhausted",     # бюджет стоимости диалога исчерпан
    "error",
)


def append_audit(
    who: str,
    what: str,
    outcome: str,
    args: dict | None = None,
    before=None,
    after=None,
    idempotency_key: str | None = None,
    detail: str | None = None,
) -> None:
    rec = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "who": who,
        "what": what,
        "outcome": outcome,
    }
    if args is not None:
        rec["args"] = args
    if before is not None:
        rec["before"] = before
    if after is not None:
        rec["after"] = after
    if idempotency_key:
        rec["idempotencyKey"] = idempotency_key
    if detail:
        rec["detail"] = detail
    with AUDIT_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def read_audit() -> list[dict]:
    if not AUDIT_FILE.exists():
        return []
    return [json.loads(line) for line in AUDIT_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]


def tail(n: int = 20) -> list[dict]:
    return read_audit()[-n:]


def clear_audit_file() -> None:
    """Стенд: чистый журнал для демо (в проде журнал не чистят никогда)."""
    AUDIT_FILE.write_text("", encoding="utf-8")
