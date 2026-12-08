"""Идемпотентность исполнения: повтор с тем же ключом возвращает
сохранённый результат и не запускает операцию второй раз.

Ключ — id подтверждения (confirmation_key): «да» по одной карточке —
одна операция, сколько бы раз его ни доставили (двойной тап, повторная
доставка сообщения). Неудачный исход (у результата ok=False) НЕ
фиксируется: ключ не должен запирать повторную попытку после сбоя.

TODO 4 — IdempotencyStore.execute(key, fn) → StoredResult: ключ уже
          есть → duplicate=True и сохранённый результат (fn не звать);
          иначе await fn(), результат с ok=True сохранить, вернуть
          duplicate=False. confirmation_key(p) = f"{action}:{id}".
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from agent.hw_confirmation import PendingAction


@dataclass
class StoredResult:
    duplicate: bool
    result: Any


class IdempotencyStore:
    def __init__(self) -> None:
        self._ops: dict[str, Any] = {}

    def __len__(self) -> int:
        return len(self._ops)

    def has(self, key: str) -> bool:
        return key in self._ops

    async def execute(self, key: str, fn: Callable[[], Awaitable[Any]]) -> StoredResult:
        raise NotImplementedError(
            "TODO 4: дубль → duplicate=True без вызова fn; успех — сохранить"
        )


def confirmation_key(p: PendingAction) -> str:
    raise NotImplementedError("TODO 4: confirmation_key — f\"{action}:{id}\"")
