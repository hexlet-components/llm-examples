"""Бизнес-система банка: in-process замена процессинга переводов.

Это «тот самый сервис», к которому оркестратор ходит за данными и
исполнением. Read-операции (баланс, получатели) доступны модели через
инструменты; сам перевод (transfer) инструментом НЕ является — его
вызывает только код оркестратора после подтверждения пользователя.

Состояние живёт в data/bank.yaml, исходник — data/bank.initial.yaml
(сброс: ``--reset-state`` или ``/reset``).

Демо-переключатель fail_next(n): следующие n вызовов transfer()
падают ProcessingUnavailableError — так воспроизводится сбой процессинга
для проверки retry-политики оркестратора.
"""
from __future__ import annotations

import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

import yaml

DATA = Path(__file__).resolve().parent.parent / "data"
INITIAL = DATA / "bank.initial.yaml"
STATE = DATA / "bank.yaml"


class ProcessingUnavailableError(Exception):
    """Инфраструктурный сбой: процессинг временно недоступен.

    Модель эту ошибку НЕ видит: оркестратор перехватывает и делает
    не больше одного повтора.
    """

    code = "processing_unavailable"


class ForbiddenError(Exception):
    code = "forbidden"


@dataclass
class Recipient:
    id: str
    name: str
    aliases: list[str] = field(default_factory=list)


@dataclass
class Account:
    user_id: str
    holder: str
    balance: int
    daily_limit: int
    spent_today: int


def _load() -> dict:
    path = STATE if STATE.exists() else INITIAL
    return yaml.safe_load(path.read_text(encoding="utf-8"))


_state: dict = _load()
_fail_next: int = 0
_call_count: int = 0
_ticket_seq: int = 100


def _save() -> None:
    STATE.write_text(yaml.safe_dump(_state, allow_unicode=True), encoding="utf-8")


def _assert_own(user_id: str) -> None:
    if user_id not in _state["accounts"]:
        raise ForbiddenError("Счёт не найден или недоступен для этого пользователя")


def reset() -> None:
    """Вернуть стенд к исходному состоянию из bank.initial.yaml."""
    global _state, _fail_next, _call_count
    shutil.copyfile(INITIAL, STATE)
    _state = _load()
    _fail_next = 0
    _call_count = 0


# --- read-операции ---

def get_account(user_id: str) -> Account:
    _assert_own(user_id)
    a = _state["accounts"][user_id]
    return Account(
        user_id=user_id,
        holder=a["holder"],
        balance=int(a["balance"]),
        daily_limit=int(a["daily_limit"]),
        spent_today=int(a.get("spent_today", 0)),
    )


def recipients(user_id: str) -> list[Recipient]:
    _assert_own(user_id)
    return [
        Recipient(id=r["id"], name=r["name"], aliases=list(r.get("aliases", [])))
        for r in _state["accounts"][user_id]["recipients"]
    ]


def transfers_count() -> int:
    return len(_state.get("transfers", []))


# --- write-операции (исполнение — только из кода оркестратора) ---

def transfer(user_id: str, recipient_id: str, amount: int) -> dict:
    """Исполнить перевод. Бросает ProcessingUnavailableError по fail_next."""
    global _fail_next, _call_count
    _assert_own(user_id)
    _call_count += 1
    if _fail_next > 0:
        _fail_next -= 1
        raise ProcessingUnavailableError("Процессинг переводов временно недоступен")
    acc = _state["accounts"][user_id]
    before = int(acc["balance"])
    acc["balance"] = before - int(amount)
    acc["spent_today"] = int(acc.get("spent_today", 0)) + int(amount)
    _state.setdefault("transfers", []).append(
        {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "user_id": user_id,
            "recipient_id": recipient_id,
            "amount": int(amount),
        }
    )
    _save()
    return {"before": before, "after": int(acc["balance"])}


def create_ticket(user_id: str, topic: str, context: str) -> dict:
    global _ticket_seq
    _assert_own(user_id)
    _ticket_seq += 1
    return {"ticket_id": f"t_{_ticket_seq}"}


# --- демо-переключатели и служебное ---

def fail_next(n: int = 1) -> None:
    global _fail_next
    _fail_next = n


def transfer_calls() -> int:
    return _call_count
