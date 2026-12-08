"""Оркестратор: цикл чата, «да — что да?», исполнение, retry, эскалация.

«Да — что да?» решает детерминированный код (classify_answer), а не LLM.
Аудит по слоям: rejected_by_contract пишет инструмент (hw_tools),
rejected_by_user / expired / executed / duplicate_suppressed / error —
оркестратор здесь.

TODO 5 — classify_answer: словари даны, напишите сопоставление
          (OPERATOR → YES → NO → TOPIC → other).
TODO 6 — with_one_retry: один повтор только на
          ProcessingUnavailableError; вторая неудача — честный отказ
          (ExecutionResult ok=False). Retry живёт здесь, не в банке, и
          применяется только к исполнению с idempotency key.
TODO 7 — run_turn + execute_transfer. Логика хода:

  1. pending нет → take_expired? → audit expired + «время истекло»
  2. pending нет, last_confirmed живёт, ответ «да» → повторная доставка
     того же подтверждения → execute_transfer (идемпотентно)
  3. pending есть: yes → confirm + execute_transfer; no → reject +
     audit rejected_by_user; operator → reject + escalate; other →
     уточнение (после MAX_CLARIFICATIONS — reject + escalate);
     topic → агент отвечает, pending живёт до TTL
  4. иначе — Runner.run(agent, thread + реплика, context=app,
     max_turns=8)

execute_transfer: idempotency.execute(key, with_one_retry(transfer)) →
duplicate → audit duplicate_suppressed; ok=False → audit error; ok →
audit executed (before/after, key).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from agents import Agent, Runner

from agent import audit, bank
from agent.hw_confirmation import MAX_CLARIFICATIONS
from agent.hw_idempotency import confirmation_key
from agent.hw_tools import AppContext

AnswerKind = str  # 'yes' | 'no' | 'operator' | 'topic' | 'other'

YES = ["да", "давай", "конечно", "подтверждаю", "согласен", "согласна", "ага", "угу", "ладно", "ок", "ok", "переводи", "отправляй"]
NO = ["нет", "неа", "отмена", "отменить", "стоп", "не надо", "не нужно", "не хочу", "не буду"]
OPERATOR = ["оператор", "человек", "менеджер", "поддержк", "живому", "живого"]
TOPIC = ["баланс", "перевод", "лимит", "получател", "счёт", "счет", "карт", "комисси", "сколько", "остаток", "рубл", "истори"]


@dataclass
class TurnOutput:
    reply: str
    thread: list = field(default_factory=list)


@dataclass
class ExecutionResult:
    ok: bool
    before: int | None = None
    after: int | None = None
    detail: str | None = None


def classify_answer(text: str) -> AnswerKind:
    t = text.lower()
    tokens = [w for w in re.sub(r"[^a-zа-яё0-9 ]", " ", t).split() if w]

    def match(words: list[str]) -> bool:
        return any(w in tokens or w in t for w in words)

    if match(OPERATOR):
        return "operator"
    if match(YES):
        return "yes"
    if match(NO):
        return "no"
    if match(TOPIC):
        return "topic"
    return "other"


async def with_one_retry(fn) -> ExecutionResult:
    try:
        return await fn()
    except bank.ProcessingUnavailableError:
        try:
            return await fn()
        except bank.ProcessingUnavailableError:
            return ExecutionResult(ok=False, detail="процессинг недоступен после одного повтора")


async def run_turn(app: AppContext, agent: Agent, thread: list, user_text: str) -> TurnOutput:
    pending = app.confirmations.active

    if pending is None:
        expired = app.confirmations.take_expired()
        if expired is not None:
            audit.append_audit(
                who=app.user_id,
                what="transfer",
                outcome="expired",
                args=expired.args,
                detail="подтверждение истекло по TTL",
            )
            return TurnOutput(
                reply=(
                    f"Время подтверждения истекло: перевод {expired.args['amount']} ₽ "
                    f"получателю {expired.args['recipient_name']} не выполнен. "
                    "Скажите перевод заново — подготовлю новую карточку."
                ),
                thread=thread,
            )
        last = app.confirmations.last_confirmed
        if last is not None and classify_answer(user_text) == "yes":
            return await execute_transfer(app, last, thread)
    else:
        answer = classify_answer(user_text)

        if answer == "yes":
            confirmed = app.confirmations.confirm(pending.id)
            return await execute_transfer(app, confirmed, thread)

        if answer == "no":
            rejected = app.confirmations.reject(pending.id)
            audit.append_audit(
                who=app.user_id,
                what="transfer",
                outcome="rejected_by_user",
                args=rejected.args,
                detail="пользователь ответил «нет» на карточке подтверждения",
            )
            return TurnOutput(
                reply=(
                    f"Отменяю: перевод {rejected.args['amount']} ₽ получателю "
                    f"{rejected.args['recipient_name']} не выполнялся, ничего не списано."
                ),
                thread=thread,
            )

        if answer == "operator":
            app.confirmations.reject(pending.id)
            reply = escalate(
                app,
                "пользователь просит оператора при активном подтверждении",
                f"Перевод {pending.args['amount']} ₽ получателю {pending.args['recipient_name']} не подтверждён.",
            )
            return TurnOutput(reply=reply, thread=thread)

        if answer == "other":
            attempts = app.confirmations.note_clarification(pending)
            if attempts >= MAX_CLARIFICATIONS:
                app.confirmations.reject(pending.id)
                reply = escalate(
                    app,
                    "исчерпаны уточнения подтверждения",
                    f"Переспросили {attempts} раза про перевод {pending.args['amount']} ₽ "
                    f"получателю {pending.args['recipient_name']}.",
                )
                return TurnOutput(reply=reply, thread=thread)
            return TurnOutput(
                reply=(
                    f"Уточню: вы подтверждаете перевод {pending.args['amount']} ₽ получателю "
                    f"{pending.args['recipient_name']}? Ответьте «да» или «нет»."
                ),
                thread=thread,
            )
        # answer == 'topic': вопрос о другом — обслуживаем агентом, pending живёт до TTL.

    result = await Runner.run(
        agent, thread + [{"role": "user", "content": user_text}], context=app, max_turns=8
    )
    reply = result.final_output if isinstance(result.final_output, str) else str(result.final_output)
    return TurnOutput(reply=reply, thread=result.to_input_list())


async def execute_transfer(app: AppContext, pending, thread: list) -> TurnOutput:
    key = confirmation_key(pending)

    async def _attempt() -> ExecutionResult:
        res = bank.transfer(
            app.user_id, pending.args["recipient_id"], pending.args["amount"]
        )
        return ExecutionResult(ok=True, before=res["before"], after=res["after"])

    stored = await app.idempotency.execute(key, lambda: with_one_retry(_attempt))

    if stored.duplicate:
        audit.append_audit(
            who=app.user_id,
            what="transfer",
            outcome="duplicate_suppressed",
            args=pending.args,
            idempotency_key=key,
            detail="повторное подтверждение — операция не выполнялась второй раз",
        )
        return TurnOutput(
            reply=(
                f"Это подтверждение уже исполнено: перевод {pending.args['amount']} ₽ "
                f"получателю {pending.args['recipient_name']} прошёл раньше. "
                "Второй раз операция не выполнялась."
            ),
            thread=thread,
        )

    outcome: ExecutionResult = stored.result
    if not outcome.ok:
        audit.append_audit(
            who=app.user_id,
            what="transfer",
            outcome="error",
            args=pending.args,
            idempotency_key=key,
            detail=outcome.detail,
        )
        return TurnOutput(
            reply=(
                "Не получилось: процессинг переводов сейчас недоступен, деньги не "
                "списаны. Попробуйте ещё раз через минуту — или напишите «оператор», "
                "я создам обращение с контекстом."
            ),
            thread=thread,
        )

    audit.append_audit(
        who=app.user_id,
        what="transfer",
        outcome="executed",
        args=pending.args,
        before=outcome.before,
        after=outcome.after,
        idempotency_key=key,
        detail=f"подтверждение {pending.id}",
    )
    return TurnOutput(
        reply=(
            f"Готово: перевод {pending.args['amount']} ₽ получателю "
            f"{pending.args['recipient_name']} выполнен. Баланс: {outcome.before} → "
            f"{outcome.after} ₽."
        ),
        thread=thread,
    )


def escalate(app: AppContext, reason: str, dialogue_summary: str) -> str:
    ticket = bank.create_ticket(app.user_id, f"Перевод: {reason}", dialogue_summary)
    audit.append_audit(
        who=app.user_id,
        what="escalate",
        outcome="escalated",
        detail=f"{reason} · тикет {ticket['ticket_id']}",
    )
    return (
        f"Передаю оператору: обращение {ticket['ticket_id']} создано, в нём контекст "
        "диалога — пересказывать не нужно."
    )
