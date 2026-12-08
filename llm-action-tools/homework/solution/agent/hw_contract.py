"""Контракт действия transfer: нормализация → бизнес-предусловия.

Смысловая часть ДЗ: сбой валидации возвращается модели машинно-читаемым
tool result (ActionError.to_tool_result) — сессия живёт, модель читает
код ошибки и подсказки (available / matches / balance / remaining) и
исправляет вызов. Коды:

  unknown_recipient      — нет такого получателя, в details список доступных
  ambiguous_recipient    — «василий» подходит двоим, в details matches
  invalid_amount         — сумму не разобрали или она не положительна
  insufficient_funds     — денег на счёте меньше суммы (details: balance)
  daily_limit_exceeded   — исчерпан дневной лимит (details: daily_limit,
                           spent_today, remaining)

Первые три — ошибка валидации: исправляйте вызов. Последние два —
бизнес-правила: модель честно отказывает, retry бессмысленен.

TODO 1a — normalize_recipient: подбор по алиасам и имени с допуском на
          падежи (общий префикс слов); 0 совпадений → unknown_recipient
          с available, 2+ → ambiguous_recipient с matches.
TODO 1b — normalize_amount: «5к», «12 000 рублей», «1,5 тысячи» → int;
          не разобрали → invalid_amount. Ветка «сумма ≤ 0» дана как
          образец кода ошибки.
TODO 1c — check_business_rules: insufficient_funds и
          daily_limit_exceeded с цифрами для честного отказа.
"""
from __future__ import annotations

import re

from agent import bank
from agent.bank import Account, Recipient

# Бизнес-коды: контракт отклонил действие — пишется audit rejected_by_contract.
# Коды валидации не аудируются: действие до бизнеса не дошло.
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


def _stem(word: str) -> str:
    """Основа слова без падежного окончания: «василия» → «васил».

    Снимаем последние 2 буквы, но не короче 3: короткие слова («ива»)
    сравниваются как есть.
    """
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


def normalize_recipient(raw: str, recipients: list[Recipient]) -> Recipient:
    key = re.sub(r"\s+", " ", str(raw).strip().lower())
    if not key:
        raise ActionError(
            "unknown_recipient",
            "Получатель не указан",
            {"available": [r.name for r in recipients]},
        )
    # Сначала алиасы (вася/маша/петров), потом полные имена.
    matches = [r for r in recipients if _recipient_matches(key, r, use_aliases=True)]
    if not matches:
        matches = [r for r in recipients if _recipient_matches(key, r, use_aliases=False)]
    if not matches:
        raise ActionError(
            "unknown_recipient",
            f"Получателя «{raw}» нет в списке сохранённых",
            {"available": [r.name for r in recipients]},
        )
    if len(matches) > 1:
        raise ActionError(
            "ambiguous_recipient",
            f"«{raw}» подходит нескольким получателям — уточните, кому именно",
            {"matches": [r.name for r in matches]},
        )
    return matches[0]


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
    """«5к», «12 000 рублей», «1,5 тысячи» → целые рубли (int)."""
    s = str(raw).strip().lower()
    s = re.sub(r"(?<=\d)\s+(?=\d)", "", s)  # «12 000» → «12000»
    s = re.sub(r"рубл\w*|руб\.?|₽|\bр\.", " ", s)
    s = re.sub(r"тыщ\w*|тыс\w*", "тыс", s).strip()
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)\s*(к|тыс\.?)?", s)
    if not m:
        raise ActionError(
            "invalid_amount",
            f"Сумму «{raw}» не разобрал",
            {"hint": "целые рубли: «5000», «5к», «12000 рублей»"},
        )
    value = float(m.group(1).replace(",", "."))
    if m.group(2):
        value *= 1000
    return round(value)


def check_business_rules(recipient: Recipient, amount: int, account: Account) -> None:
    if amount > account.balance:
        raise ActionError(
            "insufficient_funds",
            "Недостаточно денег на счёте для перевода",
            {"balance": account.balance, "requested": amount},
        )
    remaining = account.daily_limit - account.spent_today
    if amount > remaining:
        raise ActionError(
            "daily_limit_exceeded",
            "Превышен дневной лимит переводов",
            {
                "daily_limit": account.daily_limit,
                "spent_today": account.spent_today,
                "remaining": remaining,
            },
        )
