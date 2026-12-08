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
    """TODO 1 (§2): собрать allowlist сессии из проверенных claims.

    Роль даёт базовый набор; scope сужает его: write-операции доступны
    только при tariffs:write. Оператору доступны operator-инструменты
    и недоступны write-операции — предложение без исполнения.

    Подсказки: claims = {"sub", "role", "scope", "aud", ...}; scope —
    строка через пробел (OAuth), разбить .split(). Наборы — READ_OPS,
    WRITE_OPS, OPERATOR_OPS выше. Соберите Allowlist(...): read_ops —
    всем, operator'у добавить OPERATOR_OPS; write_ops — только client
    с tariffs:write.
    """
    raise NotImplementedError("TODO 1 (§2): allowlist_from_claims — роль × scope → набор операций")


def visible_tools(allowlist: Allowlist, all_tool_names: list[str]) -> list[str]:
    """TODO 3 (§5): барьер 1 — какие инструменты показываются модели.

    Правило простое: имя инструмента должно входить в read_ops или
    write_ops allowlist. Операторский инструмент виден только оператору,
    write-инструменты — только клиенту с tariffs:write, а исполнение
    (execute_tariff_change) не видно никому: его вызывает код после «да».

    Подсказка: фильтрация all_tool_names по принадлежности
    read_ops/write_ops; порядок набора сохранить.
    """
    raise NotImplementedError("TODO 3 (§5): visible_tools — фильтрация набора до LLM")


@dataclass
class Decision:
    allowed: bool
    reason: str = ""


def admit(allowlist: Allowlist, operation: str, args: dict | None = None) -> Decision:
    """TODO 4 (§5): барьер 2 — допуск операции в момент вызова, до ухода на сервер.

    Три проверки:
      операция  — имя в read_ops/write_ops allowlist сессии?
      объект    — в аргументах нет идентичности (её несёт токен);
                  operator-инструмент — единственное исключение
      лимит     — на write-операции действует лимит сессии
    Несоответствие — вызов не уходит вообще; причина вернётся модели
    как tool-результат и запишется в аудит.

    Подсказки: разрешённые имена — read_ops | write_ops. Идентичность в
    аргументах — ключи из IDENTITY_ARGS; для operator-инструментов
    (OPERATOR_OPS) аргумент subscriber_id легитимен, для остальных — нет.
    Лимит: tariff_changes_left <= 0 блокирует write-операции. Коды причин:
    operation_not_allowed:<op>, object_from_arguments:<ключи>,
    session_limit:tariff_changes — по ним пишутся тесты и аудит.
    """
    raise NotImplementedError("TODO 4 (§5): admit — субъект × операция × объект до вызова")
