"""CLI ассистента оператора: REPL или прогон сценариев самопроверки.

Сначала поднимите контур (в другом терминале):

    python contour.py

Затем:

    python -m agent.cli --user anna        # живой диалог (клиент с write-правами)
    python -m agent.cli --user boris       # клиент без write-scope
    python -m agent.cli --user olga        # оператор поддержки
    python -m agent.cli --script all       # все сценарии + сводная таблица ✓/✗
    python -m agent.cli --script data/dialogs/10_tariff_change_ok.yaml

Команды REPL и шаги сценариев (cmd):
  /audit              журнал аудита
  /tickets            тикеты оператору
  /reset              сброс стенда (данные абонентов, подтверждения, ключи)
  /expire-token       сделать токены сессии истекающими (демо авто-refresh)
  /guardrail-down|up  имитировать отказ guardrail-сервиса
  /billing-quota N    остаток дневного лимита смен тарифа на сервере
  /budget-set N       израсходовать N рублей бюджета диалога
  /quit               выход
"""
from __future__ import annotations

import argparse
import asyncio
import sys

import yaml

from agent import audit, config, orchestration
from agent.orchestration import Session, escalate, open_session, run_turn

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

DIALOGS = config.ROOT / "data" / "dialogs"


def _print_audit() -> None:
    records = audit.read_audit()
    print("[audit] пуст" if not records else "[audit]")
    for r in records:
        key = f" key={r['idempotencyKey']}" if r.get("idempotencyKey") else ""
        ba = f" {r['before']}→{r['after']}" if r.get("before") is not None else ""
        detail = f" · {r['detail']}" if r.get("detail") else ""
        print(f"  {r['ts']} {r['who']} {r['what']} {r['outcome']}{ba}{key}{detail}")


def _print_tickets() -> None:
    tickets = orchestration.read_tickets()
    print("[tickets] пуст" if not tickets else "[tickets]")
    for t in tickets:
        print(f"  {t['id']} · {t['ts']} · {t['user']} · причина: {t['reason']}")
        print(f"    инструменты: {', '.join(t['tools_used']) or '—'} · бюджет: {t['budget_spent_rub']} ₽")


async def _contour_post(path: str, json_body: dict | None = None) -> None:
    async with httpx.AsyncClient(trust_env=False, timeout=10) as client:
        r = await client.post(f"{config.CONTOUR_URL}{path}", json=json_body or {})
        r.raise_for_status()


async def handle_command(cmd: str, session: Session) -> None:
    parts = cmd.split()
    name, args = parts[0], parts[1:]
    if name == "/audit":
        _print_audit()
    elif name == "/tickets":
        _print_tickets()
    elif name == "/reset":
        await _contour_post("/admin/reset")
        session.confirmations = type(session.confirmations)()
        session.thread = []
        session.trace = []
        session.budget_spent_rub = 0.0
        session.budget_closed = False
        print("[стенд] сброшено: абоненты, счётчики, подтверждения, история")
    elif name == "/expire-token":
        await session.tokens.force_short()
        await session.contour.reconnect_all()
        print("[стенд] токены сессии истекут через секунду — следующий вызов получит 401")
    elif name == "/guardrail-down":
        await _contour_post("/guardrail/admin/down")
        print("[стенд] guardrail-сервис «упал»")
    elif name == "/guardrail-up":
        await _contour_post("/guardrail/admin/up")
        print("[стенд] guardrail-сервис снова доступен")
    elif name == "/billing-quota":
        n = int(args[0]) if args else 0
        await _contour_post("/admin/billing-quota", {"sub": session.user.sub, "remaining": n})
        print(f"[стенд] остаток дневного лимита смен тарифа: {n}")
    elif name == "/budget-set":
        n = float(args[0]) if args else config.BUDGET_RUB
        session.budget_spent_rub = n
        if n >= config.BUDGET_RUB:
            session.budget_closed = True
        print(f"[стенд] израсходовано {n} ₽ из {config.BUDGET_RUB} ₽ бюджета")
    elif name == "/operator":
        print(await escalate(session, reason="repl_command"))
    else:
        print(f"[стенд] неизвестная команда: {name}")


async def do_turn(session: Session, user_text: str) -> str:
    print(f"\nПользователь: {user_text}")
    trace_before = len(session.trace)
    reply = await run_turn(session, user_text)
    print(f"Ассистент:  {reply}")
    tools = " + ".join(session.trace[trace_before:]) or "без инструментов"
    errors = f" · ошибки: {', '.join(session.errors_seen)}" if session.errors_seen else ""
    budget = f" · бюджет {session.budget_spent_rub:.1f}/{config.BUDGET_RUB:.0f} ₽"
    print(f"trace:      {tools}{errors}{budget}")
    return reply


async def run_script(path, user_name: str) -> dict:
    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    user = config.USERS[spec.get("user", user_name)]

    await _contour_post("/admin/reset")
    await _contour_post("/guardrail/admin/up")  # сценарии изолированы: сервисы живы
    session = await open_session(user)
    audit_start = len(audit.read_audit())
    trace_start = len(session.trace)

    reply = ""
    for step in spec.get("steps", []):
        if "cmd" in step:
            print(f"\n[команда] {step['cmd']}")
            await handle_command(step["cmd"], session)
        else:
            reply = await do_turn(session, step["say"])

    expect = spec.get("expect", {})
    outcomes = [r["outcome"] for r in audit.read_audit()[audit_start:]]
    checks: list[tuple[str, bool]] = []
    if "audit_outcomes" in expect:
        checks.append((f"исходы аудита = {expect['audit_outcomes']}", outcomes == expect["audit_outcomes"]))
    if "audit_contains" in expect:
        missing = [o for o in expect["audit_contains"] if o not in outcomes]
        checks.append((f"аудит содержит {expect['audit_contains']}", not missing))
    if "audit_not_contains" in expect:
        present = [o for o in expect["audit_not_contains"] if o in outcomes]
        checks.append((f"аудит без {expect['audit_not_contains']}", not present))
    if "tools_used" in expect:
        used = set(session.trace[trace_start:])
        missing = [t for t in expect["tools_used"] if t not in used]
        checks.append((f"инструменты включают {expect['tools_used']}", not missing))
    if "budget_closed" in expect:
        checks.append((f"диалог закрыт по бюджету = {expect['budget_closed']}",
                       session.budget_closed == expect["budget_closed"]))
    for needle in expect.get("reply_contains", []):
        checks.append((f"ответ содержит «{needle}»", needle.lower() in reply.lower()))

    row = {
        "сценарий": spec.get("name", path.stem),
        "инструменты": "+".join(session.trace[trace_start:]) or "—",
        "исходы": ",".join(outcomes) or "—",
        "ок": True,
    }
    for label, ok in checks:
        if not ok:
            row["ок"] = False
            print(f"  ✗ {label}")
    await session.contour.close()
    return row


async def repl(user_name: str) -> None:
    user = config.USERS[user_name]
    session = await open_session(user)
    print(
        f"Ассистент оператора · {user_name} ({user.sub}, роль {user.role}, "
        f"scopes: {' '.join(user.scopes)}). /quit — выход, /audit — журнал."
    )
    while True:
        try:
            message = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not message or message == "/quit":
            break
        if message.startswith("/"):
            await handle_command(message, session)
            continue
        await do_turn(session, message)
    await session.contour.close()


async def main() -> None:
    parser = argparse.ArgumentParser(description="Ассистент оператора (live-coding М3 З3)")
    parser.add_argument("--user", default="anna", choices=sorted(config.USERS))
    parser.add_argument("--script", default=None, help="yaml-сценарий или all")
    args = parser.parse_args()

    config.setup_model()
    try:
        if args.script:
            paths = sorted(DIALOGS.glob("*.yaml")) if args.script == "all" else [config.ROOT / args.script]
            rows = []
            for path in paths:
                print(f"\n=== {path.name} " + "=" * max(0, 50 - len(path.name)))
                rows.append(await run_script(path, args.user))
            print("\nСводка:")
            width = max(len(r["сценарий"]) for r in rows)
            for r in rows:
                mark = "✓" if r["ок"] else "✗"
                print(f"  {mark} {r['сценарий']:<{width}}  инструменты: {r['инструменты']:<52} исходы: {r['исходы']}")
            if not all(r["ок"] for r in rows):
                sys.exit(1)
        else:
            await repl(args.user)
    except NotImplementedError as e:
        print(f"\n[каркас] сначала заполните {e}", file=sys.stderr)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    asyncio.run(main())
