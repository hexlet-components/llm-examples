#!/usr/bin/env python3
# (шаг 1): шумная выгрузка логов → чистые train/valid в chat-формате.
# Запуск: python3 prepare_data.py
# Выход:  data/train.jsonl, data/valid.jsonl
#
# Каркас готов: константы каталога, схема валидации, формат chat-строк и main().
# Ваша работа — пять правил чистки, каждое помечено TODO(шаг 1.N).
# Проверить себя: python3 smoke.py (проверки 1–5).
from __future__ import annotations

import json
import random
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "data" / "raw_logs.jsonl"
OUT = HERE / "data"

SYSTEM = (
    "Ты классификатор обращений в поддержке мобильного оператора. "
    "По сообщению клиента верни строго JSON без пояснений: "
    '{"tool": "<инструмент>", "args": {...}}. '
    "Доступные инструменты: get_my_tariff, list_tariffs, change_tariff, "
    "add_service, get_balance, create_ticket, smalltalk."
)

TOOLS = {"get_my_tariff", "list_tariffs", "change_tariff",
         "add_service", "get_balance", "create_ticket", "smalltalk"}
TARIFFS = {"Базовый", "Игровой", "Семейный", "Про"}
SERVICES = {"Музыка", "Роуминг", "Антивирус"}
TOPICS = {"internet_down", "no_signal", "billing_dispute", "sim_card", "other"}

# Схема аргументов: у трёх инструментов есть ровно один ключ-слот,
# значение — из каталога. У остальных args должен быть пуст.
ARGS_SCHEMA = {
    "change_tariff": lambda a: isinstance(a.get("tariff_code"), str)
        and a["tariff_code"] in TARIFFS and set(a) == {"tariff_code"},
    "add_service": lambda a: isinstance(a.get("service_name"), str)
        and a["service_name"] in SERVICES and set(a) == {"service_name"},
    "create_ticket": lambda a: isinstance(a.get("topic"), str)
        and a["topic"] in TOPICS and set(a) == {"topic"},
}

CYRILLIC = re.compile(r"[а-яё]", re.IGNORECASE)


def norm_text(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip().lower()


# TODO(шаг 1.1): parse_row — один диалект → (текст, label) или None.
# В выгрузке три диалекта записей:
#   v1: {"ts": ..., "text": ..., "intent": ..., "args": {...}}
#   v2: {"msg": ..., "label": {"tool": ..., "args": {...}}}
#   v3: {"dialog": ..., "gold": '{"tool": ..., "args": {...}}'}  ← gold — JSON-строка
# Битые строки (не JSON, оборванные, без обязательных полей) → None.
# Совет: оберните json.loads в try/except JSONDecodeError.
def parse_row(raw: str) -> tuple[str, dict] | None:
    raise NotImplementedError("TODO(шаг 1.1)")


# TODO(шаг 1.2): valid_label — разметка вне каталога бракуется.
# tool не из TOOLS → False; для инструментов со слотом — ARGS_SCHEMA[tool](args);
# для инструментов без слота args должен быть {}.
def valid_label(label: dict) -> bool:
    raise NotImplementedError("TODO(шаг 1.2)")


# TODO(шаг 1.3): is_junk — тестовые записи.
# Критерии: в тексте нет ни одной кириллической буквы, либо текст после
# нормализации начинается с «тест»/«проверка связи», либо короче 4 символов.
# Уже готово: CYRILLIC, norm_text().
def is_junk(t: str) -> bool:
    raise NotImplementedError("TODO(шаг 1.3)")


# TODO(шаг 1.4): mask_pii — персональные данные → плейсхолдеры.
# В логах встречаются: телефоны +7 XXX XXX-XX-XX, серии паспортов (4XXX NNNNNN),
# email, номера договора («договор № DDD-DDDD»). Заменять плейсхолдерами
# вида [ТЕЛЕФОН], [ПАСПОРТ], [EMAIL], [ДОГОВОР] — текст и разметка остаются.
# smoke-проверка 3 использует те же четыре шаблона — сверяйтесь с ней.
def mask_pii(t: str) -> str:
    raise NotImplementedError("TODO(шаг 1.4)")


# TODO(шаг 1.5): дедуп и стратифицированный сплит в main() — см. TODO ниже.
def chat_row(text: str, label: dict) -> dict:
    return {"messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": text},
        {"role": "assistant",
         "content": json.dumps(label, ensure_ascii=False)},
    ]}


def main() -> None:
    seen: set[str] = set()
    items: list[tuple[str, dict]] = []
    stats = Counter({"parsed": 0, "junk": 0, "bad_label": 0, "dup": 0, "ok": 0})

    for line in RAW.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parsed = parse_row(line)
        if parsed is None:
            stats["parsed"] += 1  # битая строка или неизвестный диалект
            continue
        text, label = parsed
        if is_junk(text):
            stats["junk"] += 1
            continue
        if not valid_label(label):
            stats["bad_label"] += 1
            continue
        text = mask_pii(text)
        key = norm_text(text)
        if key in seen:               # TODO(шаг 1.5): дедуп уже учтён здесь;
            stats["dup"] += 1        # осталось: сплит ~90/10 стратифицированно
            continue                 # по классам со своим random.Random(42)
        seen.add(key)                 # и запись data/train.jsonl + valid.jsonl
        stats["ok"] += 1
        items.append((text, label))

    # TODO(шаг 1.5): разберите items на train/valid и запишите файлы.
    # Требования:
    #   - стратификация: сплит делается внутри каждого класса отдельно,
    #     чтобы редкие классы не остались без валидации;
    #   - ~90% train / ~10% valid (min 1 запись класса в valid);
    #   - data/train.jsonl и data/valid.jsonl в формате chat_row(text, label);
    #   - воспроизводимость: random.Random(42), перемешать train и valid.
    # Ориентир масштаба: ~600 чистых записей → train ~550 / valid ~60.
    raise NotImplementedError("TODO(шаг 1.5): сплит и запись train/valid")

    print(f"строк в выгрузке : {sum(stats.values())}")
    print(f"битых/диалект    : {stats['parsed']}")
    print(f"мусор            : {stats['junk']}")
    print(f"плохая разметка  : {stats['bad_label']}")
    print(f"дубликаты        : {stats['dup']}")
    print(f"чистых           : {stats['ok']}")
    print(f"train/valid      : {len(train)}/{len(valid)}")
    print("классы (train)   :",
          json.dumps(dict(sorted(Counter(l["tool"] for _, l in train).items())),
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
