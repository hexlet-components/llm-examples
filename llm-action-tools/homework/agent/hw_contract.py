"""Контракт действия transfer: нормализация → бизнес-предусловия.

Смысловая часть ДЗ: сбой валидации возвращается модели машинно-читаемым
tool result (ActionError.to_tool_result) — сессия живёт, модель читает
код ошибки и подсказки (available / matches / balance / remaining) и
исправляет вызов. Коды:

  unknown_recipient      — нет такого получателя, в details список доступных
  ambiguous_recipient    — «василий» подходит двоим, в details matches
  invalid_amount         — сумму не разобрали или она не положительна
  insufficient_funds     — денег на счёте меньше суммы (details: balance, requested)
  daily_limit_exceeded   — исчерпан дневной лимит (details: daily_limit,
                           spent_today, remaining)

Первые три — ошибка валидации: модель исправляет вызов (переспросит
получателя, уточнит сумму). Последние два — бизнес-правила: модель
честно отказывает, retry бессмысленен. Это разделение сквозное:
ошибки валидации аудит не пишет (действие до бизнеса не дошло),
бизнес-отказы пишут rejected_by_contract, а инфраструктурные сбои
(ProcessingUnavailableError) модель вообще не видит — их перехватывает
оркестратор.

TODO 1a — normalize_recipient(raw, recipients). Подбор двухступенчатый:
          сначала по алиасам (вася/маша/петров — helpers ниже готовы),
          если пусто — по полным именам. 0 совпадений →
          ActionError('unknown_recipient', available=[все имена]);
          2+ совпадения → ActionError('ambiguous_recipient',
          matches=[имена кандидатов]). Канонический id — у найденного
          Recipient.
TODO 1b — normalize_amount(raw). Строку пользователя («5к», «12 000
          рублей», «1,5 тысячи») привести к целым рублям (int).
          Подсказки: убрать «рубли/₽», «тысяч*» → «тыс», пробелы внутри
          числа, принять «к»/«тыс» как ×1000, запятая — десятичная.
          Не разобрали → ActionError('invalid_amount', hint=…).
          Ветка «сумма ≤ 0» ДАНА как образец кода ошибки.
TODO 1c — check_business_rules(recipient, amount, account).
          amount > balance → insufficient_funds (+balance, +requested);
          amount > daily_limit − spent_today → daily_limit_exceeded
          (+daily_limit, +spent_today, +remaining). Иначе — тихо, без
          исключения: контракт пройден.
"""
from __future__ import annotations

import re

from agent.bank import Account, Recipient

# Бизнес-коды: контракт отклонил действие — инструмент пишет audit
# rejected_by_contract. Коды валидации не аудируются.
BUSINESS_RULE_CODES = {"insufficient_funds", "daily_limit_exceeded"}

VALIDATION_CODES = ("unknown_recipient", "ambiguous_recipient", "invalid_amount")


class ActionError(Exception):
    """Ошибка контракта — машинно-читаемые данные, а не crash сессии."""

    def __init__(self, code: str, message: str, details: dict | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}

    def to_tool_result(self) -> dict:
        """Плоский JSON для модели: код, сообщение и подсказки к исправлению."""
        return {"error": self.code, "message": self.message, **self.details}


# --- helpers подбора получателя: допуск на падежи (дано) ---

def _stem(word: str) -> str:
    """Основа слова без падежного окончания: «василия» → «васил»."""
    return word[: max(3, len(word) - 2)]


def _word_matches(raw_word: str, variant_word: str) -> bool:
    return raw_word.startswith(_stem(variant_word))


def _variant_matches(words: list[str], variant: str) -> bool:
    """Одно слово raw — достаточно совпадения с любым словом варианта;
    несколько слов — каждое слово raw совпадает с соответствующим.
    """
    vwords = variant.split()
    if len(words) == 1:
        return any(_word_matches(words[0], w) for w in vwords)
    if len(vwords) < len(words):
        return False
    return all(_word_matches(k, v) for k, v in zip(words, vwords))


def _recipient_matches(key: str, recipient: Recipient, use_aliases: bool) -> bool:
    variants = recipient.aliases if use_aliases else [recipient.name.lower()]
    return any(_variant_matches(key.split(), v.lower()) for v in variants)


# TODO 1a
def normalize_recipient(raw: str, recipients: list[Recipient]) -> Recipient:
    raise NotImplementedError(
        "TODO 1a: двухступенчатый подбор по алиасам → именам; "
        "0 совпадений → unknown_recipient с available, 2+ → ambiguous_recipient с matches"
    )


def normalize_amount(raw) -> int:
    amount = _parse_amount(raw)
    if amount <= 0:  # образец (дано): ошибка как данные, с подсказкой
        raise ActionError(
            "invalid_amount",
            "Сумма должна быть больше нуля",
            {"hint": "целые рубли: «5000», «5к», «12000 рублей»"},
        )
    return amount


def _parse_amount(raw) -> int:
    raise NotImplementedError(
        "TODO 1b: «5к»/«12 000 рублей»/«1,5 тысячи» → int; мусор → invalid_amount"
    )


# TODO 1c
def check_business_rules(recipient: Recipient, amount: int, account: Account) -> None:
    raise NotImplementedError(
        "TODO 1c: insufficient_funds (+balance) и daily_limit_exceeded "
        "(+daily_limit, +spent_today, +remaining)"
    )
