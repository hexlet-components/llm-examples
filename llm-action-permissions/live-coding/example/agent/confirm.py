"""Подтверждение «да — что да?»: состояние оркестратора, не текст промпта.

Взять можно только активное pending; «да» привязано к конкретному
действию; одно окно TTL; новое намерение сбрасывает старое. Ответ
пользователя классифицирует словарями — детерминированный код, не LLM.
"""
from __future__ import annotations

import time
import uuid

PENDING_TTL_SEC = 120

YES = ("да", "ага", "давай", "конечно", "подтверждаю", "подтверди", "верно", "угу")
NO = ("нет", "не надо", "отмена", "отменить", "откажись", "не нужно")
OPERATOR = ("оператор", "человека", "живой человек", "поддержку", "менеджера", "специалиста")


class Pending:
    def __init__(self, action: str, card: dict) -> None:
        self.id = f"p_{uuid.uuid4().hex[:8]}"
        self.action = action          # "tariff_change"
        self.card = card              # что показано пользователю
        self.args = card.get("args", {})
        self.created_at = time.monotonic()
        self.state = "pending"

    def expired(self) -> bool:
        return time.monotonic() - self.created_at > PENDING_TTL_SEC


class ConfirmationStore:
    """Одно активное подтверждение на сессию."""

    def __init__(self) -> None:
        self.active: Pending | None = None
        self.last_confirmed: Pending | None = None

    def create(self, action: str, card: dict) -> Pending:
        self.active = Pending(action, card)  # новое намерение сбрасывает старое
        return self.active

    def _live(self) -> Pending | None:
        if self.active and self.active.expired():
            self.active.state = "expired"
            return None
        return self.active

    def confirm(self) -> Pending | None:
        p = self._live()
        if p is None:
            return None
        p.state = "confirmed"
        self.last_confirmed = p
        self.active = None
        return p

    def reject(self) -> Pending | None:
        p = self._live()
        if p is None:
            return None
        p.state = "rejected"
        self.active = None
        return p

    def drop(self) -> Pending | None:
        """Сброс без исхода пользователю (например, решением guardrail)."""
        p, self.active = self.active, None
        return p

    def force_expire(self) -> None:
        if self.active:
            self.active.state = "expired"
            self.active = None


def classify_answer(text: str) -> str:
    """Ответ на карточку действия: yes / no / operator / topic."""
    lowered = text.strip().lower()
    if any(lowered.startswith(w) or f" {w}" in f" {lowered}" for w in YES):
        return "yes"
    if any(lowered.startswith(w) or f" {w}" in f" {lowered}" for w in NO):
        return "no"
    if any(w in lowered for w in OPERATOR):
        return "operator"
    return "topic"  # смена темы: обслуживаем, pending живёт
