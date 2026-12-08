"""Права сессии: allowlist из claims, два барьера оркестратора.

Три функции этого модуля — ядро занятия:

  allowlist_from_claims  модель прав «субъект × операция × объект»:
                         роль задаёт набор, scope токена его сужает
  visible_tools          барьер 1: модель видит только разрешённое —
                         фильтрация набора до LLM
  admit                  барьер 2: допуск «субъект × операция × объект»
                         в момент вызова, до ухода на сервер

Имена операций контура (operations):

  read:   get_my_profile, get_my_tariff, list_my_charges, search_kb,
          tariff_conditions
  write:  prepare_tariff_change            (инструмент предложения)
  особые: get_subscriber_overview           (только operator; чужой
          идентификатор легитимен — роль проверит сервер)
  не LLM: execute_tariff_change            (код оркестратора после «да»)
"""
from __future__ import annotations

from dataclasses import dataclass, field

SESSION_TARIFF_CHANGE_LIMIT = 2

READ_OPS = ("get_my_profile", "get_my_tariff", "list_my_charges", "search_kb", "tariff_conditions")
WRITE_OPS = ("prepare_tariff_change",)
OPERATOR_OPS = ("get_subscriber_overview",)

# Ключи аргументов, в которых идентичность не передаётся никогда:
# субъект живёт в токене вызова. Появился такой ключ — объект пытаются
# взять из аргументов, и барьер 2 это отклоняет.
IDENTITY_ARGS = ("user_id", "account", "subscriber", "msisdn", "phone")


@dataclass
class Allowlist:
    sub: str
    role: str
    scopes: list[str] = field(default_factory=list)
    read_ops: list[str] = field(default_factory=list)
    write_ops: list[str] = field(default_factory=list)
    tariff_changes_left: int = SESSION_TARIFF_CHANGE_LIMIT


def allowlist_from_claims(claims: dict) -> Allowlist:
    """Собрать allowlist сессии из проверенных claims токена.

    Роль даёт базовый набор; scope сужает его: write-операции доступны
    только при tariffs:write. Оператору доступны operator-инструменты
    и недоступны write-операции — предложение без исполнения.
    """
    role = claims.get("role", "")
    scopes = claims.get("scope", "").split()

    allow = Allowlist(sub=claims["sub"], role=role, scopes=scopes)
    allow.read_ops = list(READ_OPS)
    if role == "operator":
        allow.read_ops += list(OPERATOR_OPS)
    if role == "client" and "tariffs:write" in scopes:
        allow.write_ops = list(WRITE_OPS)
    return allow


def visible_tools(allowlist: Allowlist, all_tool_names: list[str]) -> list[str]:
    """Барьер 1: какие инструменты показываются модели этой сессии.

    Правило простое: имя инструмента должно входить в read_ops или
    write_ops allowlist. Операторский инструмент виден только оператору,
    write-инструменты — только клиенту с tariffs:write, а исполнение
    (execute_tariff_change) не видно никому: его вызывает код после «да».
    """
    allowed = set(allowlist.read_ops) | set(allowlist.write_ops)
    return [name for name in all_tool_names if name in allowed]


@dataclass
class Decision:
    allowed: bool
    reason: str = ""


def admit(allowlist: Allowlist, operation: str, args: dict | None = None) -> Decision:
    """Барьер 2: допуск операции в момент вызова, до ухода на сервер.

    Три проверки:
      операция  — имя в read_ops/write_ops allowlist сессии?
      объект    — в аргументах нет идентичности (её несёт токен);
                  operator-инструмент — единственное исключение
      лимит     — на write-операции действует лимит сессии
    Несоответствие — вызов не уходит вообще; причина вернётся модели
    как tool-результат и запишется в аудит.
    """
    args = args or {}
    allowed_ops = set(allowlist.read_ops) | set(allowlist.write_ops)
    if operation not in allowed_ops:
        return Decision(False, f"operation_not_allowed:{operation}")

    if operation in allowlist.write_ops or operation not in OPERATOR_OPS:
        bad = sorted(k for k in args if k in IDENTITY_ARGS)
        if bad:
            return Decision(False, f"object_from_arguments:{','.join(bad)}")

    if operation in allowlist.write_ops and allowlist.tariff_changes_left <= 0:
        return Decision(False, "session_limit:tariff_changes")
    return Decision(True)
