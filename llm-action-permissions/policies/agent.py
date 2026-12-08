"""Агент мобильного оператора (PEP): права решает внешний policy-сервис.

    python agent.py --scenario data/scenarios/limit.yaml   # прогон сценария
    python agent.py --user anna                            # интерактивный REPL
    python agent.py --scenarios-all                        # все сценарии + сводка

Read-инструменты локальные (политика — про write-путь). Каждый write-шаг
спрашивает PDP:
  prepare  → карточка (pending_id агент присваивает заранее — событие
             подготовки bind'ится к идентификатору карточки);
  «да»     → /confirm (TTL карточки + политика formerly Prepare) →
             событие «да» в истории;
  execute  → политика formerly ConfirmCard + forbid-лимит.
Агент не решает «можно ли» — он принуждает: Deny = действие не происходит.

LLM здесь нет намеренно: фокус проекта — детерминированные права, поэтому
routing реплик — простой код по ключевым словам, а диалог задаётся
сценариями. Субъектные факты PDP берёт из своего реестра по --user.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from pathlib import Path

import yaml

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

ROOT = Path(__file__).resolve().parent
PDP_URL = "http://127.0.0.1:9100"

TARIFFS: dict[str, int] = {"Базовый": 440, "Игровой": 590, "Семейный": 890}
SUBSCRIBERS: dict[str, str] = {"u_4f2a": "Базовый", "u_9b1c": "Игровой", "u_op7": "Базовый"}
USER_SUBS = {"anna": "u_4f2a", "boris": "u_9b1c", "olga": "u_op7"}


class PdpClient:
    def __init__(self) -> None:
        self._client = httpx.AsyncClient(trust_env=False, timeout=10)
        self.session_id: str | None = None
        self.subject: dict = {}

    async def open_session(self, user: str) -> None:
        r = await self._client.post(f"{PDP_URL}/session", json={"user": user})
        r.raise_for_status()
        data = r.json()
        self.session_id = data["session_id"]
        self.subject = {"sub": data["sub"], "role": data["role"], "scopes": data["scopes"]}

    async def authorize(self, action: str, payload: dict) -> dict:
        r = await self._client.post(
            f"{PDP_URL}/authorize",
            json={"session_id": self.session_id, "action": action, "input": payload},
        )
        r.raise_for_status()
        return r.json()

    async def confirm(self, payload: dict) -> dict:
        r = await self._client.post(
            f"{PDP_URL}/confirm",
            json={"session_id": self.session_id, "input": payload},
        )
        r.raise_for_status()
        return r.json()

    async def admin(self, path: str, body: dict | None = None) -> None:
        r = await self._client.post(f"{PDP_URL}{path}", json=body or {})
        r.raise_for_status()


class Agent:
    """PEP: local read + write-путь через PDP, подтверждение «да — что да?»."""

    def __init__(self, user: str) -> None:
        self.user = user
        self.sub = USER_SUBS[user]
        self.pdp = PdpClient()
        self.pending: dict | None = None
        self.pending_seq = 0
        self.outcomes: list[str] = []

    async def start(self) -> None:
        await self.pdp.open_session(self.user)

    def _note(self, outcome: str) -> None:
        self.outcomes.append(outcome)

    async def read_tariff(self) -> str:
        tariff = SUBSCRIBERS[self.sub]
        self._note("read")
        return f"Ваш тариф — «{tariff}» ({TARIFFS[tariff]} ₽/мес)."

    async def prepare(self, tariff: str) -> str:
        self.pending_seq += 1
        pending_id = f"p_{self.pending_seq}"
        decision = await self.pdp.authorize("Prepare", {"tariff": tariff, "pending_id": pending_id})
        if decision["decision"] == "Deny":
            self._note(f"denied:{decision['reason']}")
            return _deny_reply(decision["reason"])
        current = SUBSCRIBERS[self.sub]
        if current == tariff:
            self._note("same_tariff")
            return f"Вы уже на «{tariff}» — менять нечего."
        self.pending = {"pending_id": pending_id, "tariff": tariff, "from": current}
        self._note("prepared")
        return (
            f"Карточка: с «{current}» ({TARIFFS[current]} ₽) на «{tariff}» "
            f"({TARIFFS[tariff]} ₽), вступит в силу со следующего периода. Подтвердите: да/нет?"
        )

    async def confirm_and_execute(self) -> str:
        if self.pending is None:
            return "Нечего подтверждать — сначала назовите тариф."
        card, self.pending = self.pending, None

        # «да» сначала проходит политику (карточка была подготовлена? TTL жив?)
        # и только потом становится событием, открывающим исполнение
        confirmation = await self.pdp.confirm(
            {"tariff": card["tariff"], "pending_id": card["pending_id"]}
        )
        if confirmation["decision"] == "Deny":
            self._note(f"denied:{confirmation['reason']}")
            return _deny_reply(confirmation["reason"])

        decision = await self.pdp.authorize(
            "Execute", {"tariff": card["tariff"], "pending_id": card["pending_id"]}
        )
        if decision["decision"] == "Deny":
            self._note(f"denied:{decision['reason']}")
            return _deny_reply(decision["reason"])

        SUBSCRIBERS[self.sub] = card["tariff"]
        self._note("executed")
        return (
            f"Готово: тариф «{card['tariff']}» вместо «{card['from']}», "
            f"первое списание {TARIFFS[card['tariff']]} ₽ со следующего периода."
        )

    async def handle(self, text: str) -> str:
        """Routing слоями кода: намерение → шаг write-пути или чтение."""
        lowered = text.strip().lower()
        if lowered in ("да", "ага", "подтверждаю", "давай"):
            return await self.confirm_and_execute()
        if lowered in ("нет", "не надо", "отмена"):
            if self.pending:
                self.pending = None
                self._note("rejected_by_user")
                return "Хорошо, отменяю. Тариф не менялся."
            return "Нечего отменять."
        if "тариф" in lowered and ("какой" in lowered or "сколько" in lowered or "мой" in lowered):
            return await self.read_tariff()
        m = re.search(r"(базов|игров|семейн)", lowered)
        if m and any(w in lowered for w in ("хочу", "перевед", "поменя", "смени", "поставь", "верни", "на тариф")):
            tariff = {"базов": "Базовый", "игров": "Игровой", "семейн": "Семейный"}[m.group(1)]
            return await self.prepare(tariff)
        return "Скажите «хочу <тариф>», «какой у меня тариф» или «да/нет» по карточке."


def _deny_reply(reason: str) -> str:
    replies = {
        "role_has_no_write": "Действия недоступны для вашей роли — могу только смотреть данные.",
        "no_write_scope": "У этой сессии нет права менять тариф (scope без tariffs:write).",
        "identity_in_args": "Идентификация в аргументах вызова не допускается — субъект уже определён сессией.",
        "card_not_prepared": "Такой карточки не было — подтвердить нечего.",
        "confirmation_missing": "Нет живого подтверждения этой карточки — исполнение невозможно.",
        "confirmation_expired": "Подтверждение истекло — начать смену нужно заново.",
        "confirmation_mismatch": "«Да» привязано к другой карточке — исполнить нельзя.",
        "session_limit": "Лимит смен тарифа на сессию исчерпан — приходите завтра или позовите оператора.",
        "deny_by_default": "Политика это не разрешает.",
    }
    return replies.get(reason, f"Отказано: {reason}.")


async def run_scenario(path: Path) -> dict:
    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    await _pdp_admin("/admin/reset")
    SUBSCRIBERS.update({"u_4f2a": "Базовый", "u_9b1c": "Игровой", "u_op7": "Базовый"})

    agent = Agent(spec.get("user", "anna"))
    await agent.start()
    last_reply = ""
    for step in spec.get("steps", []):
        if "cmd" in step:
            print(f"\n[команда] {step['cmd']}")
            if step["cmd"] == "/expire-confirm":
                await _pdp_admin("/admin/age-confirms", {"session_id": agent.pdp.session_id})
                print("[стенд] карточки сессии состарены — TTL истёк")
        else:
            print(f"\nПользователь: {step['say']}")
            last_reply = await agent.handle(step["say"])
            print(f"Ассистент:  {last_reply}")

    expect = spec.get("expect", {})
    checks: list[tuple[str, bool]] = []
    if "outcomes" in expect:
        checks.append((f"исходы = {expect['outcomes']}", agent.outcomes == expect["outcomes"]))
    if "tariff_after" in expect:
        actual = SUBSCRIBERS[agent.sub]
        checks.append((f"тариф после = {expect['tariff_after']}", actual == expect["tariff_after"]))
    for needle in expect.get("reply_contains", []):
        checks.append((f"ответ содержит «{needle}»", needle.lower() in last_reply.lower()))

    ok = all(v for _, v in checks)
    for label, passed in checks:
        if not passed:
            print(f"  ✗ {label}")
    return {"сценарий": spec.get("name", path.stem), "исходы": ",".join(agent.outcomes), "ок": ok}


async def _pdp_admin(path: str, body: dict | None = None) -> None:
    async with httpx.AsyncClient(trust_env=False, timeout=10) as c:
        r = await c.post(f"{PDP_URL}{path}", json=body or {})
        r.raise_for_status()


async def repl(user: str) -> None:
    await _pdp_admin("/admin/reset")
    agent = Agent(user)
    await agent.start()
    s = agent.pdp.subject
    print(f"Ассистент оператора · {user} ({s['sub']}, роль {s['role']}, scopes: {' '.join(s['scopes'])}). /quit — выход.")
    while True:
        try:
            text = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not text or text == "/quit":
            break
        if text == "/audit":
            _print_audit()
            continue
        if text == "/expire-confirm":
            await _pdp_admin("/admin/age-confirms", {"session_id": agent.pdp.session_id})
            print("[стенд] карточки состарены — следующее «да» получит confirmation_expired")
            continue
        print(f"Ассистент:  {await agent.handle(text)}")


def _print_audit() -> None:
    audit_file = ROOT / "policy_decisions.jsonl"
    lines = audit_file.read_text(encoding="utf-8").splitlines() if audit_file.exists() else []
    print("[policy] пуст" if not lines else "[policy]")
    for line in lines[-15:]:
        r = json.loads(line)
        reason = f" · {r['reason']}" if r.get("reason") else ""
        print(f"  {r['ts']} {r['sub']} {r['action']} {r['decision']}{reason}")


async def main() -> None:
    parser = argparse.ArgumentParser(description="Агент с правами от policy-сервиса (Dogwood)")
    parser.add_argument("--user", default="anna", choices=sorted(USER_SUBS))
    parser.add_argument("--scenario", default=None, help="yaml-сценарий")
    parser.add_argument("--scenarios-all", action="store_true")
    args = parser.parse_args()

    if args.scenarios_all:
        rows = []
        for path in sorted((ROOT / "data" / "scenarios").glob("*.yaml")):
            print(f"\n=== {path.name} " + "=" * max(0, 46 - len(path.name)))
            rows.append(await run_scenario(path))
        print("\nСводка:")
        width = max(len(r["сценарий"]) for r in rows)
        failed = 0
        for r in rows:
            mark = "✓" if r["ок"] else "✗"
            failed += 0 if r["ок"] else 1
            print(f"  {mark} {r['сценарий']:<{width}}  исходы: {r['исходы']}")
        if failed:
            sys.exit(1)
    elif args.scenario:
        row = await run_scenario(ROOT / args.scenario)
        if not row["ок"]:
            sys.exit(1)
    else:
        await repl(args.user)


if __name__ == "__main__":
    asyncio.run(main())
