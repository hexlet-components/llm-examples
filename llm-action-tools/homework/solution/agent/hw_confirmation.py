"""Подтверждение как state machine: pending → confirmed | rejected | expired.

Подтверждение — состояние оркестратора, а не текст промпта. Переходы
заданы списком: подтвердить rejected или исполнить expired нельзя.
Одно активное pending: новое намерение сбрасывает предыдущее. TTL
ограничивает жизнь карточки; last_confirmed держит окно для
идемпотентного повтора «да» (двойной тап ≠ новое согласие).

TODO 3 — методы ConfirmationStore: active/last_confirmed (ленивый
          expiry), confirm/reject (через _transition), expire_if_needed,
          force_expire (демо-переключатель /expire), take_expired
          (отдать истёкшее один раз — оркестратор напишет audit expired),
          note_clarification.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

PENDING_TTL_SEC = 60.0
MAX_CLARIFICATIONS = 2

ConfirmationState = str  # 'pending' | 'confirmed' | 'rejected' | 'expired'


@dataclass
class PendingAction:
    id: str
    action: str
    args: dict
    state: ConfirmationState = "pending"
    created_at: float = field(default_factory=time.time)
    expires_at: float = 0.0
    clarification_attempts: int = 0

    def __post_init__(self) -> None:
        if not self.expires_at:
            self.expires_at = self.created_at + PENDING_TTL_SEC


class InvalidTransitionError(Exception):
    def __init__(self, from_state: str, to_state: str):
        super().__init__(f"Недопустимый переход подтверждения: {from_state} → {to_state}")
        self.from_state = from_state
        self.to_state = to_state


# Переходы заданы списком: подтверждение одноразовое.
TRANSITIONS: dict[str, list[str]] = {
    "pending": ["confirmed", "rejected", "expired"],
    "confirmed": [],
    "rejected": [],
    "expired": [],
}


class ConfirmationStore:
    def __init__(self) -> None:
        self._current: PendingAction | None = None
        self._last: PendingAction | None = None
        self._seq = 0

    def create(self, action: str, args: dict) -> PendingAction:
        self._seq += 1
        pending = PendingAction(id=f"conf_{self._seq}", action=action, args=args)
        self._current = pending  # одно активное pending: новое сбрасывает старое
        return pending

    @property
    def active(self) -> PendingAction | None:
        p = self._current
        if p is None:
            return None
        self.expire_if_needed(p)
        return p if p.state == "pending" else None

    @property
    def last_confirmed(self) -> PendingAction | None:
        p = self._last
        if p is None or p.state != "confirmed" or time.time() > p.expires_at:
            return None
        return p

    def confirm(self, id_: str) -> PendingAction:
        return self._transition(id_, "confirmed")

    def reject(self, id_: str) -> PendingAction:
        return self._transition(id_, "rejected")

    def expire_if_needed(self, p: PendingAction) -> PendingAction:
        if p.state == "pending" and time.time() > p.expires_at:
            p.state = "expired"
        return p

    def force_expire(self) -> None:
        """Демо-переключатель /expire: истечь активное pending немедленно."""
        p = self._current
        if p is not None and p.state == "pending":
            p.expires_at = time.time() - 1
            self.expire_if_needed(p)

    def take_expired(self) -> PendingAction | None:
        """Отдать истёкшее pending один раз (для audit expired) и забыть."""
        p = self._current
        if p is None:
            return None
        self.expire_if_needed(p)
        if p.state == "expired":
            self._current = None
            return p
        return None

    def note_clarification(self, p: PendingAction) -> int:
        p.clarification_attempts += 1
        return p.clarification_attempts

    def _transition(self, id_: str, to_state: str) -> PendingAction:
        p = self._current
        if p is None or p.id != id_:
            raise InvalidTransitionError("pending", to_state)
        self.expire_if_needed(p)
        if to_state not in TRANSITIONS[p.state]:
            raise InvalidTransitionError(p.state, to_state)
        p.state = to_state
        if to_state == "confirmed":
            self._last = p
        return p
