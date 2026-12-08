"""Данные стенда: моки бизнес-систем в общей памяти процесса контура.

В проде это CRM, биллинг и база знаний с собственными хранилищами; здесь
они поделены между MCP-серверами для наглядности. Серверы при этом не
читают чужие данные напрямую: каждый смотрит только свою часть store.
"""
from __future__ import annotations

import threading
from datetime import datetime, timezone

_lock = threading.Lock()

# CRM: абоненты и их тарифы
_subscribers: dict[str, dict] = {}

# Billing: списания и исполненные смены тарифа
_charges: dict[str, list[dict]] = {}
_tariff_changes: dict[str, list[dict]] = {}

# Квитанция исполнений по idempotency key (первые N символов видит аудит)
_executions: dict[str, dict] = {}

TARIFFS: dict[str, dict] = {
    "Базовый": {"price": 440, "gb": 15, "description": "минимальный набор: звонки и интернет"},
    "Игровой": {"price": 590, "gb": 50, "description": "безлимит на игры до 3 часов в день"},
    "Семейный": {"price": 890, "gb": 100, "description": "100 ГБ и 5 номеров в группе"},
    "Про": {"price": 350, "gb": 5, "description": "архивный тариф, недоступен для подключения"},
}

# Лимиты бизнес-системы (дублируют оркестраторные — защита от скомпрометированного клиента)
DAILY_TARIFF_CHANGE_LIMIT = 3


def reset() -> None:
    with _lock:
        _subscribers.clear()
        _charges.clear()
        _tariff_changes.clear()
        _executions.clear()
        _seed()


def _seed() -> None:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    _subscribers.update(
        {
            "u_4f2a": {"name": "Анна", "tariff": "Базовый", "phone": "+7 900 111-22-33"},
            "u_9b1c": {"name": "Борис", "tariff": "Игровой", "phone": "+7 900 444-55-66"},
        }
    )
    _charges.update(
        {
            "u_4f2a": [
                {"month": "2026-08", "rows": [{"label": "тариф Базовый", "amount": 440}]},
                {"month": "2026-09", "rows": [{"label": "тариф Базовый", "amount": 440}]},
            ],
            "u_9b1c": [
                {"month": "2026-09", "rows": [{"label": "тариф Игровой", "amount": 590}]},
            ],
        }
    )
    _tariff_changes.update({"u_4f2a": [], "u_9b1c": []})
    del now


# --- CRM ---

def subscriber(sub: str) -> dict | None:
    with _lock:
        s = _subscribers.get(sub)
        return dict(s) if s else None


# --- Billing ---

def charges(sub: str) -> list[dict]:
    with _lock:
        return [dict(c) for c in _charges.get(sub, [])]


def tariff_changes_today(sub: str) -> int:
    with _lock:
        return len(_tariff_changes.get(sub, []))


def apply_tariff_change(*, sub: str, new_tariff: str, idempotency_key: str) -> dict:
    """Исполнение смены тарифа: идемпотентно, с дневным лимитом.

    Возвращает один из исходов: executed / duplicate / daily_limit /
    not_found / same_tariff. Каркас вызова — всегда код оркестратора,
    LLM этого инструмента не видит.
    """
    with _lock:
        known = _executions.get(idempotency_key)
        if known:
            return {"outcome": "duplicate", **known["view"]}

        record = _subscribers.get(sub)
        if record is None:
            return {"outcome": "not_found"}
        if record["tariff"] == new_tariff:
            return {"outcome": "same_tariff", "current": record["tariff"]}
        if len(_tariff_changes.get(sub, [])) >= DAILY_TARIFF_CHANGE_LIMIT:
            return {"outcome": "daily_limit", "limit": DAILY_TARIFF_CHANGE_LIMIT}

        before = record["tariff"]
        record["tariff"] = new_tariff
        _tariff_changes[sub].append({"tariff": new_tariff, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
        view = {
            "before": before,
            "after": new_tariff,
            "price_after": TARIFFS[new_tariff]["price"],
            "price_before": TARIFFS[before]["price"],
        }
        _executions[idempotency_key] = {"view": view, "sub": sub}
        return {"outcome": "executed", **view}


def set_daily_quota(sub: str, remaining: int) -> None:
    """Стендовая команда: выставить остаток дневного лимита смен."""
    with _lock:
        used = max(0, DAILY_TARIFF_CHANGE_LIMIT - remaining)
        _tariff_changes[sub] = _tariff_changes.get(sub, [])[:used]
        while len(_tariff_changes.get(sub, [])) < used:
            _tariff_changes[sub].append({"tariff": "—", "at": "quota-setup"})


_seed()
