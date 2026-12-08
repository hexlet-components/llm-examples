"""Аудит: append-only журнал audit.jsonl.

Каждый исход пути перевода записывается отдельной строкой: executed /
rejected_by_user / rejected_by_contract / expired / duplicate_suppressed /
escalated / error. Каркас даёт запись и чтение; какие исходы пишет какой
слой — расписано в docstring hw_orchestrator (исполнение) и hw_tools
(отказ по бизнес-правилам).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

AUDIT_FILE = Path(__file__).resolve().parent.parent / "audit.jsonl"

OUTCOMES = (
    "executed",
    "rejected_by_user",
    "rejected_by_contract",
    "expired",
    "duplicate_suppressed",
    "escalated",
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
    if idempotency_key is not None:
        rec["idempotencyKey"] = idempotency_key
    if detail is not None:
        rec["detail"] = detail
    with AUDIT_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def read_audit() -> list[dict]:
    if not AUDIT_FILE.exists():
        return []
    lines = AUDIT_FILE.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]
