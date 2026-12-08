"""Подтверждение как state machine: pending → confirmed | rejected | expired.

Подтверждение — состояние оркестратора, а не текст промпта. Переходы
заданы списком TRANSITIONS (дано): подтвердить rejected или исполнить
expired нельзя. Одно активное pending: новое намерение сбрасывает
предыдущее. TTL ограничивает жизнь карточки; last_confirmed держит окно
для идемпотентного повтора «да» (двойной тап ≠ новое согласие).

TODO 3 — методы ConfirmationStore:
  active / last_confirmed  — свойства с ленивым expiry: сначала
      expire_if_needed, потом отдать pending (или confirmed в окне TTL)
  confirm(id) / reject(id) — через _transition; confirm фиксирует _last
  expire_if_needed(p)      — pending за expires_at → expired
  force_expire()           — демо-переключатель /expire: expires_at в
                             прошлое + expire_if_needed
  take_expired()           — если текущее стало expired, отдать его
                             ОДИН раз и обнулить _current (оркестратор
                             по этому напишет audit expired)
  note_clarification(p)    — +1 к переспросам, вернуть счётчик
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
        raise NotImplementedError("TODO 3: active — ленивый expiry, отдать pending или None")

    @property
    def last_confirmed(self) -> PendingAction | None:
        raise NotImplementedError(
            "TODO 3: last_confirmed — подтверждённое в окне TTL или None"
        )

    def confirm(self, id_: str) -> PendingAction:
        raise NotImplementedError("TODO 3: confirm — переход в confirmed, фиксация _last")

    def reject(self, id_: str) -> PendingAction:
        raise NotImplementedError("TODO 3: reject — переход в rejected")

    def expire_if_needed(self, p: PendingAction) -> PendingAction:
        raise NotImplementedError("TODO 3: expire_if_needed — pending за TTL → expired")

    def force_expire(self) -> None:
        """Демо-переключатель /expire: истечь активное pending немедленно."""
        raise NotImplementedError("TODO 3: force_expire — expires_at в прошлое")

    def take_expired(self) -> PendingAction | None:
        raise NotImplementedError(
            "TODO 3: take_expired — отдать истёкшее один раз, обнулить _current"
        )

    def note_clarification(self, p: PendingAction) -> int:
        raise NotImplementedError("TODO 3: note_clarification — +1 и вернуть счётчик")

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
