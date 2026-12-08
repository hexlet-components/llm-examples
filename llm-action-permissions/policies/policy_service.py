"""Policy-сервис (PDP): решения о правах выдаёт Dogwood-политика.

    python policy_service.py        # 127.0.0.1:9100, один воркер

Архитектура PEP/PDP: агент (agent.py) — точка принуждения (enforcement
point): перед каждым write-шагом спрашивает сервис; сам решений не
принимает. Сервис — точка решения (decision point): держит per-session
authorizer dogwood-py и отвечает по политикам из policies/tariff.dw.

Путь «да — что да?» в политиках:
  Prepare    → разрешён клиенту с tariffs:write (идентичность — не аргумент);
              Allow фиксируется в журнале карточек (с wall-clock ts)
  ConfirmCard→ разрешён, только если та же карточка (tariff+pending_id)
              недавно готовилась — formerly Prepare; событие «да» пишется
              в историю политики и открывает путь к исполнению
  Execute    → разрешён, только если было подтверждение той же карточки —
              formerly ConfirmCard; плюс forbid-лимит: не более двух
              исполнений за сессию (count_within request-событий)

Субъектные факты (sub/role/scopes) сервис берет из своего реестра стенда
(POST /session {"user": ...}). В бою они приехали бы из проверенного JWT —
как demo-issuer в основном лайв-кодинге занятия; это упрощение проговорено
в README.

Честные оговорки (подробно в README):
  - dogwood-py — неофициальный экспериментальный PyO3-порт reference
    интерпретатора; прод-аналог паттерна — AgentCore Policy;
  - живые события не несут таймстемпов (все ts=0) — окна formerly в live
    не закрываются, поэтому TTL карточки (между prepare и «да»)
    дополнительно проверяет сервис по wall clock; семантика окон закрыта
    replay-тестами (smoke, data/traces/);
  - вердикт биндинга — строка Allow/Deny без причины: reason у Deny
    синтезирует сервис из собственного журнала сессии.

Стендовые команды: /admin/reset (сброс сессий), /admin/age-confirms
(состарить карточки и подтверждения сессии — демо TTL).
"""
from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import uvicorn
from dogwood import native
from dotenv import load_dotenv
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")  # опционально: .env рядом с сервисом
POLICY_FILE = ROOT / "policies" / "tariff.dw"
SCHEMA_FILE = ROOT / "policies" / "schema.cedarschema"
AUDIT_FILE = ROOT / "policy_decisions.jsonl"

PORT = int(os.environ.get("POLICY_PORT", "9100"))
SESSION_IDLE_SEC = int(os.environ.get("SESSION_IDLE_SEC", "3600"))
CARD_TTL_SEC = int(os.environ.get("CARD_TTL_SEC", "120"))
TARIFF_CHANGE_LIMIT = 2  # только для синтеза reason; само число считает политика
IDENTITY_KEYS = ("user_id", "account", "phone")

USERS: dict[str, dict] = {
    "anna": {"sub": "u_4f2a", "role": "client", "scopes": ["tariffs:read", "tariffs:write", "charges:read"]},
    "boris": {"sub": "u_9b1c", "role": "client", "scopes": ["tariffs:read", "charges:read"]},
    "olga": {"sub": "u_op7", "role": "operator", "scopes": ["tariffs:read", "charges:read", "support:read"]},
}


def _audit(record: dict) -> None:
    record = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), **record}
    with AUDIT_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


@dataclass
class Session:
    session_id: str
    subject: dict
    created_at: float = field(default_factory=time.monotonic)
    last_seen: float = field(default_factory=time.monotonic)
    authorizer: object = None
    cards: dict[str, dict] = field(default_factory=dict)        # pending_id → {tariff, ts}
    confirmations: dict[str, dict] = field(default_factory=dict)  # pending_id → {tariff, ts}
    execute_requests: int = 0


class PolicyService:
    """Per-session authorizer'ы + сервисные проверки, которых нет в политике."""

    def __init__(self) -> None:
        self._policy = POLICY_FILE.read_text(encoding="utf-8")
        self._schema = SCHEMA_FILE.read_text(encoding="utf-8")
        report = native.validate_policy(self._policy, self._schema)
        if not report.get("passed"):
            raise SystemExit(f"политики не прошли валидацию: {report['errors']}")
        self._sessions: dict[str, Session] = {}

    def _evict_stale(self) -> None:
        now = time.monotonic()
        for sid in [s for s, v in self._sessions.items() if now - v.last_seen > SESSION_IDLE_SEC]:
            del self._sessions[sid]

    def _session(self, session_id: str) -> Session:
        s = self._sessions.get(session_id)
        if s is None:
            raise KeyError(f"нет сессии {session_id}")
        s.last_seen = time.monotonic()
        return s

    def open_session(self, user: str) -> Session:
        subject = USERS[user]
        s = Session(
            session_id=f"sess_{uuid.uuid4().hex[:8]}",
            subject=dict(subject),
            authorizer=native.NativeAuthorizer(self._policy, self._schema),
        )
        self._sessions[s.session_id] = s
        self._evict_stale()
        return s

    def reset(self) -> None:
        self._sessions.clear()

    def age_cards(self, session_id: str, seconds: int) -> None:
        """Стенд: сдвинуть карточки и подтверждения сессии в прошлое (демо TTL)."""
        s = self._session(session_id)
        for journal in (s.cards, s.confirmations):
            for entry in journal.values():
                entry["ts"] -= seconds

    def authorize(self, session_id: str, action: str, payload: dict) -> dict:
        """Решение по политике: {decision: Allow|Deny, reason}.

        Событие запроса пишется в историю политики независимо от вердикта
        (наблюдение до решения) — лимит считает и отклонённые попытки.
        """
        s = self._session(session_id)
        input_data = {**payload, **s.subject}
        if action == "Execute":
            s.execute_requests += 1

        verdict = s.authorizer.authorize_request(
            f"Tel::Action::{action}", self._principal(s), self._resource(), input_data
        )
        decision = "Allow" if verdict == "Allow" else "Deny"
        reason = "" if decision == "Allow" else self._explain(s, action, payload)

        if action == "Prepare" and decision == "Allow":
            s.cards[payload["pending_id"]] = {"tariff": payload.get("tariff"), "ts": time.monotonic()}

        result = {"decision": decision, "reason": reason}
        _audit({"session": session_id, "sub": s.subject["sub"], "action": action, **result})
        return result

    def confirm(self, session_id: str, payload: dict) -> dict:
        """«Да» по карточке: сервисные факты → решение политики → событие в историю.

        Событие запроса пишется в историю политики даже при Deny — поэтому
        PDP не предлагает политике «да» без живой карточки: подтверждение
        без подготовленной карточки — не факт, и фантома в истории быть не
        должно. Живые события не несут таймстемпов, окно formerly Prepare
        в live не закрывается — время жизни карточки (prepare → «да»)
        тоже проверяет сервис.
        """
        s = self._session(session_id)
        pending_id = payload.get("pending_id")
        card = s.cards.get(pending_id)
        reason = None
        if card is None:
            reason = "card_not_prepared"
        elif time.monotonic() - card["ts"] > CARD_TTL_SEC:
            reason = "confirmation_expired"
        if reason is not None:
            result = {"decision": "Deny", "reason": reason, "recorded": False}
            _audit({"session": session_id, "sub": s.subject["sub"], "action": "ConfirmCard", **result})
            return result

        verdict = s.authorizer.authorize_request(
            "Tel::Action::ConfirmCard", self._principal(s), self._resource(),
            {**payload, **s.subject},
        )
        decision = "Allow" if verdict == "Allow" else "Deny"
        if decision == "Allow":
            s.confirmations[pending_id] = {"tariff": payload.get("tariff"), "ts": time.monotonic()}
        reason = "" if decision == "Allow" else self._explain(s, "ConfirmCard", payload)
        result = {"decision": decision, "reason": reason, "recorded": decision == "Allow"}
        _audit({"session": session_id, "sub": s.subject["sub"], "action": "ConfirmCard", **result})
        return result

    def _explain(self, s: Session, action: str, payload: dict) -> str:
        """Reason у Deny: биндинг отдаёт только строку, причину называет сервис."""
        if any(k in payload for k in IDENTITY_KEYS):
            return "identity_in_args"
        if action in ("Prepare", "ConfirmCard", "Execute"):
            if s.subject["role"] != "client":
                return "role_has_no_write"
            if "tariffs:write" not in s.subject["scopes"]:
                return "no_write_scope"
            if action == "ConfirmCard":
                if payload.get("pending_id") not in s.cards:
                    return "card_not_prepared"
                return "confirmation_mismatch"
            if action == "Execute":
                if payload.get("pending_id") not in s.confirmations:
                    return "confirmation_missing"
                if s.execute_requests > TARIFF_CHANGE_LIMIT:
                    return "session_limit"
                return "confirmation_mismatch"
        return "deny_by_default"

    @staticmethod
    def _principal(s: Session) -> str:
        return f'Tel::OAuthUser::"{s.subject["sub"]}"'

    @staticmethod
    def _resource() -> str:
        return 'Tel::Gateway::"pdp"'


SERVICE = PolicyService()


async def health(request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", "sessions": len(SERVICE._sessions)})


async def open_session(request: Request) -> JSONResponse:
    body = await request.json()
    user = body.get("user", "")
    if user not in USERS:
        return JSONResponse({"error": "unknown_user"}, status_code=400)
    s = SERVICE.open_session(user)
    return JSONResponse({"session_id": s.session_id, "sub": s.subject["sub"],
                         "role": s.subject["role"], "scopes": s.subject["scopes"]})


async def authorize(request: Request) -> JSONResponse:
    body = await request.json()
    try:
        result = SERVICE.authorize(body["session_id"], body["action"], body.get("input", {}))
    except KeyError as e:
        return JSONResponse({"error": str(e)}, status_code=404)
    return JSONResponse(result)


async def confirm(request: Request) -> JSONResponse:
    body = await request.json()
    try:
        result = SERVICE.confirm(body["session_id"], body.get("input", {}))
    except KeyError as e:
        return JSONResponse({"error": str(e)}, status_code=404)
    return JSONResponse(result)


async def admin_reset(request: Request) -> JSONResponse:
    SERVICE.reset()
    return JSONResponse({"ok": True})


async def admin_age_cards(request: Request) -> JSONResponse:
    body = await request.json()
    SERVICE.age_cards(body["session_id"], int(body.get("seconds", CARD_TTL_SEC + 1)))
    return JSONResponse({"ok": True})


def build_app() -> Starlette:
    return Starlette(
        routes=[
            Route("/health", health, methods=["GET"]),
            Route("/session", open_session, methods=["POST"]),
            Route("/authorize", authorize, methods=["POST"]),
            Route("/confirm", confirm, methods=["POST"]),
            Route("/admin/reset", admin_reset, methods=["POST"]),
            Route("/admin/age-confirms", admin_age_cards, methods=["POST"]),
        ],
    )


if __name__ == "__main__":
    # один воркер: authorizer однопоточный (unsendable), история сессии живёт в процессе
    uvicorn.run(build_app(), host="127.0.0.1", port=PORT, log_level="warning")
