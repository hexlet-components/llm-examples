"""Идемпотентность исполнения: повтор с тем же ключом возвращает
сохранённый результат и не запускает операцию второй раз.

Ключ — id подтверждения (confirmation_key): «да» по одной карточке —
одна операция, сколько бы раз его ни доставили. Неудачный исход (ок=False)
не фиксируется: ключ не должен запирать повторную попытку после сбоя.

TODO 4 — IdempotencyStore.execute (StoredResult.duplicate) и
          confirmation_key.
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
        if key in self._ops:
            return StoredResult(duplicate=True, result=self._ops[key])
        result = await fn()
        if getattr(result, "ok", True):
            self._ops[key] = result
        return StoredResult(duplicate=False, result=result)


def confirmation_key(p: PendingAction) -> str:
    return f"{p.action}:{p.id}"
