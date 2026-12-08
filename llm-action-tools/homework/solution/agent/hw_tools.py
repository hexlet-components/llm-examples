"""Инструменты агента банка.

Read-инструменты (баланс, получатели) — всегда; prepare_transfer —
единственный инструмент действия у модели. Перевод (bank.transfer)
инструментом НЕ является: его вызывает только оркестратор после явного
«да» пользователя. user_id приходит из контекста рана
(RunContextWrapper), а не из аргументов модели.

Точка перехвата ошибок — здесь: ActionError возвращается модели как
данные (to_tool_result), прочие исключения пробрасываются — инфраструктура
не для модели.

TODO 2a — prepare_transfer: контракт → pending → карточка; ActionError
          бизнес-кода → audit rejected_by_contract; любой ActionError →
          app.errors_seen + to_tool_result() в ответ инструмента.
TODO 2b — build_agent + AGENT_PROMPT: главное правило — «ошибка
          инструмента — данные для исправления вызова, а не повод
          начинать диалог заново».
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
    app = ctx.context
    app.trace.append("prepare_transfer")
    try:
        target = normalize_recipient(recipient, bank.recipients(app.user_id))
        value = normalize_amount(amount)
        acc = bank.get_account(app.user_id)
        check_business_rules(target, value, acc)
        pending = app.confirmations.create(
            "transfer",
            {"recipient_id": target.id, "recipient_name": target.name, "amount": value},
        )
        return {
            "pending_id": pending.id,
            "card": {
                "to": target.name,
                "amount": value,
                "balance_before": acc.balance,
                "balance_after": acc.balance - value,
                "remaining_limit_after": acc.daily_limit - acc.spent_today - value,
                "ttl_sec": round(PENDING_TTL_SEC),
            },
            "next": "перескажи карточку и спроси подтверждение «да/нет»",
        }
    except ActionError as e:
        # Ошибка контракта — машинно-читаемый tool result: сессия живёт,
        # модель читает код и подсказки и исправляет вызов.
        app.errors_seen.append(e.code)
        if e.code in BUSINESS_RULE_CODES:
            audit.append_audit(
                who=app.user_id,
                what="transfer",
                outcome="rejected_by_contract",
                args={"recipient": recipient, "amount": amount},
                detail=e.message,
            )
        return e.to_tool_result()


AGENT_PROMPT = (
    "Ты — ассистент чата банка. Отвечай на вопросы о балансе, лимитах и "
    "получателях через инструменты. "
    "Пользователь просит перевести деньги — вызывай prepare_transfer и "
    "пересказывай карточку: кому, сколько, каким станет баланс; спроси "
    "подтверждение «да/нет». "
    "Если prepare_transfer вернул ошибку — это данные, а не сбой: прочитай "
    "код и подсказки (available, matches, balance, remaining) и исправь "
    "вызов — уточни получателя у пользователя или скорректируй сумму; при "
    "нарушении бизнес-правил честно перескажи отказ с цифрами. Не начинай "
    "диалог заново. "
    "Сам ты НЕ исполняешь перевод: исполнение происходит после явного «да» "
    "пользователя, вне тебя."
)


def build_agent(model_name: str | None = None) -> Agent:
    from agent import config

    return Agent(
        name="Ассистент банка",
        instructions=AGENT_PROMPT,
        model=model_name or config.MODEL_NAME,
        tools=[get_balance, list_recipients, prepare_transfer],
    )
