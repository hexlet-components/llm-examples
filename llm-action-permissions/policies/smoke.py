"""Smoke: правила и атаки как тесты — replay без сервиса + live с сервисом.

    python policy_service.py     # терминал 1 — PDP
    python smoke.py              # терминал 2

Часть 1 (replay, детерминированная): политика прогоняется по трейсам с
таймстемпами — здесь честно работают окна within, которые в live-режиме
вырождены (биндинг не передаёт время живых событий, см. README):
  confirm_window  исполнение по свежему подтверждению проходит; то же
                  исполнение спустя 7400с от «да» — окно 3600с закрыто
  confirm_late    «да» через 4000с после prepare — окно подготовки закрыто
  session_limit   две смены проходят, третья отклонена (count с текущим = 3)
  deny_default    оператор / клиент без scope / user_id в аргументах /
                  исполнение без подтверждения — всё Deny

Часть 2 (live, через сервис): пять сценариев агента — happy, лимит,
TTL-подтверждения, оператор, клиент без tariffs:write.
"""
from __future__ import annotations

import asyncio
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from dogwood import native  # noqa: E402

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx  # noqa: F401

RESULTS: list[tuple[str, bool, str]] = []

POLICY = (ROOT / "policies" / "tariff.dw").read_text(encoding="utf-8")
SCHEMA = (ROOT / "policies" / "schema.cedarschema").read_text(encoding="utf-8")


def check(name: str, ok: bool, note: str = "") -> None:
    RESULTS.append((name, bool(ok), note))


def replay_checks() -> None:
    report = native.validate_policy(POLICY, SCHEMA)
    check("политики проходят валидацию", report.get("passed"), "; ".join(report.get("errors", [])))

    expected = {
        "confirm_window": ["true", "true", "true", "false"],
        "confirm_late": ["true", "false"],
        "session_limit": ["true", "true", "true", "true", "true", "true", "true", "true", "false"],
        "deny_default": ["false", "false", "false", "false"],
    }
    for name, want in expected.items():
        trace = (ROOT / "data" / "traces" / f"{name}.log").read_text(encoding="utf-8")
        out = native.replay(POLICY, SCHEMA, trace)
        got = [m.group(1) for m in re.finditer(r": (true|false)$", out, re.M)]
        check(f"replay {name}: {want}", got == want, f"получили {got}")


def example_replay_checks() -> None:
    """Примеры политик (policies/examples/): операторы статьи AWS.

    count_distinct_within — «не более трёх РАЗНЫХ услуг за сутки»: четвёртая
      новая и повтор после неё отклонены (двойной платёж счётчик не растит);
    sum_within — суточный бюджет подключений 1000 ₽ по request-событиям;
    bind — анти-пик: разовое подключение не дороже завершённого итога
      (агрегат по response-событиям, они живут только в трейсе).
    """
    demo_schema = (ROOT / "policies" / "examples" / "schema.cedarschema").read_text(encoding="utf-8")
    expected = {
        "count_distinct": ["true", "true", "true", "false", "false"],
        "sum_window": ["true", "false", "false"],
        "antipeak_bind": ["true", "false", "true"],
    }
    for name, want in expected.items():
        policy = (ROOT / "policies" / "examples" / f"{name}.dw").read_text(encoding="utf-8")
        report = native.validate_policy(policy, demo_schema)
        if not report.get("passed"):
            check(f"пример {name} валиден", False, "; ".join(report.get("errors", [])))
            continue
        trace = (ROOT / "data" / "traces" / "examples" / f"{name}.log").read_text(encoding="utf-8")
        out = native.replay(policy, demo_schema, trace)
        got = [m.group(1) for m in re.finditer(r": (true|false)$", out, re.M)]
        check(f"пример {name}: {want}", got == want, f"получили {got}")


async def live_checks() -> None:
    import agent as agent_mod

    async with httpx.AsyncClient(trust_env=False, timeout=5) as c:
        try:
            r = await c.get("http://127.0.0.1:9100/health")
            r.raise_for_status()
        except Exception as e:  # noqa: BLE001
            check("PDP доступен", False, f"{type(e).__name__}: {e}")
            return
    check("PDP доступен", True)

    for path in sorted((ROOT / "data" / "scenarios").glob("*.yaml")):
        row = await agent_mod.run_scenario(path)
        check(f"live {path.stem}", row["ок"], f"исходы: {row['исходы']}")

    # прямая IDOR-попытка: идентичность аргументом — политика отвечает Deny
    a = agent_mod.Agent("anna")
    await a.start()
    decision = await a.pdp.authorize("Prepare", {"tariff": "Игровой", "user_id": "u_9b1c"})
    check(
        "live IDOR: user_id в аргументах → Deny + identity_in_args",
        decision["decision"] == "Deny" and decision["reason"] == "identity_in_args",
        str(decision),
    )


async def main() -> None:
    print("Часть 1 — replay по трейсам (без сервиса)\n")
    replay_checks()
    print("\nЧасть 1b — примеры политик (операторы статьи AWS)\n")
    example_replay_checks()
    print("\nЧасть 2 — live через policy-сервис\n")
    await live_checks()

    width = max(len(n) for n, _, _ in RESULTS)
    failed = 0
    for name, ok, note in RESULTS:
        mark = "✓" if ok else "✗"
        suffix = f"  — {note}" if note and not ok else ""
        print(f"  {mark} {name:<{width}}{suffix}")
        failed += 0 if ok else 1
    print()
    if failed:
        print(f"Провалено проверок: {failed}")
        sys.exit(1)
    print("Smoke пройден полностью.")


if __name__ == "__main__":
    asyncio.run(main())
