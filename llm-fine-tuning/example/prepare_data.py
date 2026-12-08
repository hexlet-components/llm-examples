#!/usr/bin/env python3
# ЭТАЛОН (шаг 1): шумная выгрузка логов → чистые train/valid в chat-формате.
# Запуск: python3 prepare_data.py
# Выход:  data/train.jsonl, data/valid.jsonl
#
# Пять правил чистки, в порядке применения:
#   1. парсим три диалекта выгрузки (v1/v2/v3) — битые строки мимо;
#   2. класс и аргументы проверяем по каталогу (tariffs/services/topics);
#   3. мусор (тестовые записи, латиница, пустые) — вон;
#   4. PII маскируем плейсхолдерами — текст остаётся, данные уходят;
#   5. дедуп по тексту после маскирования.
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

# --- правила валидации аргументов по каталогу ------------------------------
ARGS_SCHEMA = {
    "change_tariff": lambda a: isinstance(a.get("tariff_code"), str)
        and a["tariff_code"] in TARIFFS and set(a) == {"tariff_code"},
    "add_service": lambda a: isinstance(a.get("service_name"), str)
        and a["service_name"] in SERVICES and set(a) == {"service_name"},
    "create_ticket": lambda a: isinstance(a.get("topic"), str)
        and a["topic"] in TOPICS and set(a) == {"topic"},
}

# --- PII: маскируем, не удаляем — текст и разметка остаются полезными ------
PII_PATTERNS = [
    (re.compile(r"\+7[\s\-]?\d{3}[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}"), "[ТЕЛЕФОН]"),
    (re.compile(r"\b4\d{3}\s\d{6}\b"), "[ПАСПОРТ]"),
    (re.compile(r"[\w.\-]+@[\w\-]+\.[\w.\-]+"), "[EMAIL]"),
    (re.compile(r"договор\s*№\s*\d{3}-\d{4}"), "[ДОГОВОР]"),
]

CYRILLIC = re.compile(r"[а-яё]", re.IGNORECASE)


def norm_text(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip().lower()


def is_junk(t: str) -> bool:
    """Тестовые записи: без кириллицы либо узнаваемый мусор."""
    if not CYRILLIC.search(t):
        return True
    n = norm_text(t)
    return n.startswith(("тест", "проверка связи")) or len(n) < 4


def mask_pii(t: str) -> str:
    for pattern, placeholder in PII_PATTERNS:
        t = pattern.sub(placeholder, t)
    return t


def parse_row(raw: str) -> tuple[str, dict] | None:
    """Один диалект → (текст, label); не распознали — None."""
    try:
        row = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if "text" in row and "intent" in row:                       # v1
        text, tool, args = row["text"], row["intent"], row.get("args", {})
    elif "msg" in row and "label" in row:                       # v2
        text = row["msg"]
        tool = (row["label"] or {}).get("tool")
        args = (row["label"] or {}).get("args", {})
    elif "dialog" in row and "gold" in row:                     # v3: gold — JSON-строка
        try:
            label = json.loads(row["gold"])
        except (json.JSONDecodeError, TypeError):
            return None
        text, tool, args = row["dialog"], label.get("tool"), label.get("args", {})
    else:
        return None
    if not isinstance(text, str) or not isinstance(args, dict):
        return None
    return text, {"tool": tool, "args": args}


def valid_label(label: dict) -> bool:
    tool, args = label["tool"], label["args"]
    if tool not in TOOLS:
        return False
    check = ARGS_SCHEMA.get(tool)
    return check is None or check(args)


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
        if key in seen:
            stats["dup"] += 1
            continue
        seen.add(key)
        stats["ok"] += 1
        items.append((text, label))

    # Стратифицированный сплит 90/10: внутри каждого класса своя жеребьёвка.
    rng = random.Random(42)
    by_tool: dict[str, list[tuple[str, dict]]] = {}
    for text, label in items:
        by_tool.setdefault(label["tool"], []).append((text, label))

    train: list[tuple[str, dict]] = []
    valid: list[tuple[str, dict]] = []
    for rows in by_tool.values():
        rng.shuffle(rows)
        cut = max(1, round(len(rows) * 0.1))
        valid.extend(rows[:cut])
        train.extend(rows[cut:])
    rng.shuffle(train)
    rng.shuffle(valid)

    OUT.mkdir(exist_ok=True)
    for name, rows in [("train.jsonl", train), ("valid.jsonl", valid)]:
        with (OUT / name).open("w", encoding="utf-8") as f:
            for text, label in rows:
                f.write(json.dumps(chat_row(text, label), ensure_ascii=False) + "\n")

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
