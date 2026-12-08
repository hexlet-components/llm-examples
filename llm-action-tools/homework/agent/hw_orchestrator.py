"""Оркестратор: цикл чата, «да — что да?», исполнение, retry, эскалация.

«Да — что да?» решает детерминированный код (classify_answer), а не LLM.
Аудит по слоям: rejected_by_contract пишет инструмент (hw_tools),
rejected_by_user / expired / executed / duplicate_suppressed / error —
оркестратор здесь.

TODO 5 — classify_answer(text): сопоставление по словарям ниже,
          порядок проверки: OPERATOR → YES → NO → TOPIC → other.
          Слово из словаря либо совпадает с токеном реплики, либо
          содержится в ней подстрокой (для «не надо», «поддержк...»).

TODO 6 — with_one_retry(fn): один повтор ТОЛЬКО на
          ProcessingUnavailableError; вторая неудача — честный отказ
          ExecutionResult(ok=False, detail=…). Чужие исключения
          пробрасываются. Retry живёт здесь, не в банке, и применяется
          только к исполнению с idempotency key (безопасный повтор).

TODO 7 — run_turn + execute_transfer. Логика хода:

  1. pending нет → take_expired()? → audit expired (what="transfer",
     args, detail="подтверждение истекло по TTL") + ответ «время
     истекло, перевод не выполнен, скажите заново»
  2. pending нет, но last_confirmed живёт и classify_answer == 'yes' →
     повторная доставка того же подтверждения (двойной тап) →
     execute_transfer — идемпотентность подавит дубль
  3. pending есть, classify_answer:
     yes     → confirm + execute_transfer
     no      → reject + audit rejected_by_user + «отменяю, ничего не
               списано»
     operator→ reject + escalate(...)
     other   → note_clarification; attempts ≥ MAX_CLARIFICATIONS →
               reject + escalate, иначе переспрос «да/нет» по карточке
     topic   → вопрос об остальном: обслуживаем агентом, pending живёт
               до TTL (не блокируем вопрос о балансе)
  4. иначе — Runner.run(agent, thread + реплика, context=app,
     max_turns=8); ответ — result.final_output; история —
     result.to_input_list()

execute_transfer(app, pending, thread):
  key = confirmation_key(pending)
  stored = app.idempotency.execute(key, with_one_retry(bank.transfer))
  duplicate → audit duplicate_suppressed (+key) + «уже исполнено, второй
              раз операция не выполнялась»
  ok=False  → audit error (+key, detail) + «процессинг недоступен, деньги
              не списаны, попробуйте позже или напишите оператор»
  ok=True   → audit executed (before/after, +key) + «Готово: перевод …
              выполнен. Баланс: … → …»

Эскалация (escalate) дана готовой: тикет + audit escalated.
"""
from __future__ import annotations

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
    raise NotImplementedError(
        "TODO 5: OPERATOR → YES → NO → TOPIC → other по словарям выше"
    )


async def with_one_retry(fn) -> ExecutionResult:
    raise NotImplementedError(
        "TODO 6: один повтор на ProcessingUnavailableError, потом ok=False; чужие — проброс"
    )


async def run_turn(app: AppContext, agent: Agent, thread: list, user_text: str) -> TurnOutput:
    raise NotImplementedError("TODO 7: run_turn — логика хода из docstring модуля")


async def execute_transfer(app: AppContext, pending, thread: list) -> TurnOutput:
    raise NotImplementedError("TODO 7: execute_transfer — идемпотентность + retry + аудит")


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
