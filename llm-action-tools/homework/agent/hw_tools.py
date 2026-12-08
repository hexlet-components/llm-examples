"""Инструменты агента банка.

Read-инструменты (баланс, получатели) — готовы; prepare_transfer —
единственный инструмент действия у модели. Перевод (bank.transfer)
инструментом НЕ является: его вызывает только оркестратор после явного
«да» пользователя. user_id приходит из контекста рана
(RunContextWrapper), а не из аргументов модели.

Здесь находится точка перехвата ошибок — главный приём ДЗ:

    try:
        ...контракт...
    except ActionError as e:
        return e.to_tool_result()   # модель читает и исправляет вызов
    # прочие исключения пробрасываются — инфраструктура не для модели

TODO 2a — prepare_transfer: normalize_recipient → normalize_amount →
          check_business_rules → confirmations.create(...) → вернуть
          карточку {pending_id, card: {to, amount, balance_before,
          balance_after, remaining_limit_after, ttl_sec}, next}.
          Каждый ActionError: app.errors_seen.append(e.code); если код
          бизнес-правила (BUSINESS_RULE_CODES) — audit rejected_by_contract
          (what="transfer", args={recipient, amount}); вернуть
          e.to_tool_result(). Не забудьте app.trace.append(
          "prepare_transfer") в начале — по нему печатается trace.
TODO 2b — AGENT_PROMPT и build_agent. В инструкции обязательно:
          prepare_transfer → пересказать карточку → спросить «да/нет»;
          «ошибка инструмента — данные, а не сбой: прочитай код и
          подсказки (available, matches, balance, remaining), исправь
          вызов или честно перескажи отказ»; «исполнение происходит
          после «да» пользователя, вне тебя». Модель — config.MODEL_NAME
          (её ставит config.setup_model() до build_agent).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from agents import Agent, RunContextWrapper, function_tool

from agent import audit, bank
from agent.hw_confirmation import ConfirmationStore, PENDING_TTL_SEC
from agent.hw_contract import (
    BUSINESS_RULE_CODES,
    ActionError,
    check_business_rules,
    normalize_amount,
    normalize_recipient,
)
from agent.hw_idempotency import IdempotencyStore


@dataclass
class AppContext:
    user_id: str
    confirmations: ConfirmationStore
    idempotency: IdempotencyStore
    trace: list[str] = field(default_factory=list)
    errors_seen: list[str] = field(default_factory=list)


def make_app(user_id: str) -> AppContext:
    return AppContext(
        user_id=user_id,
        confirmations=ConfirmationStore(),
        idempotency=IdempotencyStore(),
    )


@function_tool
def get_balance(ctx: RunContextWrapper[AppContext]) -> dict:
    """Баланс счёта клиента в рублях и остаток дневного лимита переводов."""
    app = ctx.context
    app.trace.append("get_balance")
    acc = bank.get_account(app.user_id)
    return {
        "balance": acc.balance,
        "daily_limit": acc.daily_limit,
        "spent_today": acc.spent_today,
        "remaining_limit": acc.daily_limit - acc.spent_today,
    }


@function_tool
def list_recipients(ctx: RunContextWrapper[AppContext]) -> dict:
    """Сохранённые получатели переводов клиента: id, имя, псевдонимы."""
    app = ctx.context
    app.trace.append("list_recipients")
    return {
        "recipients": [
            {"id": r.id, "name": r.name, "aliases": r.aliases}
            for r in bank.recipients(app.user_id)
        ]
    }


@function_tool
def prepare_transfer(
    ctx: RunContextWrapper[AppContext], recipient: str, amount: str
) -> dict:
    """Подготовить перевод сохранённому получателю.

    Ничего не исполняет: перевод произойдёт только после явного «да»
    пользователя. recipient — имя получателя, как его назвал
    пользователь; amount — сумма, как её услышали («5000», «5к»,
    «12000 рублей»).
    """
    raise NotImplementedError(
        "TODO 2a: контракт → pending → карточка; ActionError → errors_seen "
        "(бизнес-коды → audit rejected_by_contract) + to_tool_result()"
    )


AGENT_PROMPT: str | None = None  # TODO 2b


def build_agent(model_name: str | None = None) -> Agent:
    from agent import config

    if AGENT_PROMPT is None:
        raise NotImplementedError("TODO 2b: AGENT_PROMPT — инструкция агента")
    return Agent(
        name="Ассистент банка",
        instructions=AGENT_PROMPT,
        model=model_name or config.MODEL_NAME,
        tools=[get_balance, list_recipients, prepare_transfer],
    )
