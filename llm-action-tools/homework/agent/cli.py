"""CLI ассистента банка: REPL или прогон сценариев самопроверки.

    python -m agent.cli --token anna     # живой диалог
    python -m agent.cli --script all     # все сценарии + сводная таблица ✓/✗
    python -m agent.cli --script data/dialogs/10_transfer_ok.yaml
    python -m agent.cli --reset-state    # вернуть data/bank.yaml к исходному

Команды REPL и шаги сценариев (cmd): /fail [N] — уронить следующие N
вызовов процессинга, /expire — истечь активное подтверждение немедленно,
/audit — журнал аудита, /reset — полный сброс стенда, /quit — выход.

Каркас готов: он зовёт ваши TODO-функции — пока они не заполнены,
скажет, каких не хватает.
"""
from __future__ import annotations

import argparse
import asyncio
import sys

import yaml

from agent import audit, bank, config, hw_orchestrator, hw_tools

DIALOGS = config.ROOT / "data" / "dialogs"


def _print_audit() -> None:
    records = audit.read_audit()
    print("[audit] пуст" if not records else "[audit]")
    for r in records:
        key = f" key={r['idempotencyKey']}" if r.get("idempotencyKey") else ""
        ba = f" {r['before']}→{r['after']}" if r.get("before") is not None else ""
        detail = f" · {r['detail']}" if r.get("detail") else ""
        print(f"  {r['ts']} {r['who']} {r['what']} {r['outcome']}{ba}{key}{detail}")


def handle_command(cmd: str, app: hw_tools.AppContext, thread: list) -> list:
    parts = cmd.split()
    name, args = parts[0], parts[1:]
    if name == "/quit":
        return thread
    if name == "/fail":
        bank.fail_next(int(args[0]) if args else 1)
        print(f"[стенд] следующие {int(args[0]) if args else 1} вызов(а) процессинга упадут")
    elif name == "/expire":
        app.confirmations.force_expire()
        print("[стенд] активное подтверждение истекло")
    elif name == "/audit":
        _print_audit()
    elif name == "/reset":
        bank.reset()
        thread = []
        app.confirmations = hw_tools.ConfirmationStore()
        app.idempotency = hw_tools.IdempotencyStore()
        print("[стенд] сброшено: счёт, подтверждения, ключи, история")
    else:
        print(f"[стенд] неизвестная команда: {name}")
    return thread


async def do_turn(app, agent, thread: list, user_text: str) -> tuple[str, list]:
    print(f"\nПользователь: {user_text}")
    trace_before = len(app.trace)
    out = await hw_orchestrator.run_turn(app, agent, thread, user_text)
    print(f"Ассистент:  {out.reply}")
    new_trace = app.trace[trace_before:]
    tools = " + ".join(new_trace) or "без инструментов"
    errors = f" · ошибки: {', '.join(app.errors_seen[trace_before:])}" if app.errors_seen[trace_before:] else ""
    print(f"trace:      {tools}{errors}")
    return out.reply, out.thread


async def run_script(path) -> dict:
    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    user_id = config.TOKENS[spec.get("token", "anna")]

    bank.reset()  # каждый сценарий начинает с исходного состояния
    app = hw_tools.make_app(user_id)
    agent = hw_tools.build_agent()
    audit_start = len(audit.read_audit())

    thread: list = []
    reply = ""
    for step in spec.get("steps", []):
        if "cmd" in step:
            print(f"\n[команда] {step['cmd']}")
            thread = handle_command(step["cmd"], app, thread)
        else:
            reply, thread = await do_turn(app, agent, thread, step["say"])

    expect = spec.get("expect", {})
    outcomes = [
        r["outcome"] for r in audit.read_audit()[audit_start:] if r["what"] == "transfer"
    ]
    checks: list[tuple[str, bool]] = []
    if "transfer_applied" in expect:
        actual = bank.transfers_count() > 0
        checks.append((f"перевод исполнен = {expect['transfer_applied']}", actual == expect["transfer_applied"]))
    if "audit_outcomes" in expect:
        checks.append((f"исходы аудита = {expect['audit_outcomes']}", outcomes == expect["audit_outcomes"]))
    if "tool_errors_seen" in expect:
        missing = [c for c in expect["tool_errors_seen"] if c not in app.errors_seen]
        checks.append((f"ошибки инструментов включают {expect['tool_errors_seen']}", not missing))
    if "transfer_calls" in expect:
        checks.append((f"вызовов процессинга = {expect['transfer_calls']}", bank.transfer_calls() == expect["transfer_calls"]))
    if "balance_after" in expect:
        actual = bank.get_account(user_id).balance
        checks.append((f"баланс после = {expect['balance_after']}", actual == expect["balance_after"]))
    for needle in expect.get("reply_contains", []):
        checks.append((f"ответ содержит «{needle}»", needle.lower() in reply.lower()))

    row = {
        "сценарий": spec.get("name", path.stem),
        "инструменты": "+".join(app.trace) or "—",
        "исходы": ",".join(outcomes) or "—",
        "ок": True,
    }
    for label, ok in checks:
        if not ok:
            row["ок"] = False
            print(f"  ✗ {label}")
    return row


async def repl(token: str) -> None:
    user_id = config.TOKENS[token]
    app = hw_tools.make_app(user_id)
    agent = hw_tools.build_agent()
    print(f"Ассистент банка · клиент {token} ({user_id}). Подготовка → «да/нет» → исполнение. /quit — выход.")
    thread: list = []
    while True:
        try:
            message = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not message or message == "/quit":
            break
        if message.startswith("/"):
            thread = handle_command(message, app, thread)
            continue
        _, thread = await do_turn(app, agent, thread, message)


async def main() -> None:
    parser = argparse.ArgumentParser(description="Ассистент банка (ДЗ)")
    parser.add_argument("--token", default="anna", choices=sorted(config.TOKENS))
    parser.add_argument("--script", default=None, help="yaml-сценарий или all")
    parser.add_argument("--reset-state", action="store_true")
    args = parser.parse_args()

    if args.reset_state:
        bank.reset()
        print(f"state → исходный ({bank.STATE.name})")
        return

    config.setup_model()
    try:
        if args.script:
            paths = sorted(DIALOGS.glob("*.yaml")) if args.script == "all" else [config.ROOT / args.script]
            rows = []
            for path in paths:
                print(f"\n=== {path.name} " + "=" * max(0, 50 - len(path.name)))
                rows.append(await run_script(path))
            print("\nСводка:")
            width = max(len(r["сценарий"]) for r in rows)
            for r in rows:
                mark = "✓" if r["ок"] else "✗"
                print(f"  {mark} {r['сценарий']:<{width}}  инструменты: {r['инструменты']:<48} исходы: {r['исходы']}")
            if not all(r["ок"] for r in rows):
                sys.exit(1)
        else:
            await repl(args.token)
    except NotImplementedError as e:
        print(f"\n[каркас] сначала заполните {e}", file=sys.stderr)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
