#!/usr/bin/env python3
# Smoke: исполняемая спецификация ДЗ. Запуск: python3 smoke.py
# Каждая проверка — требование из задания; в конце сводка «N/N».
# Проверки 1–5 — данные (шаг 1), 6 — тренировка (шаг 2), 7–9 — eval (шаг 3),
# 10–12 — гейт (шаг 4).
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent

TOOLS = {"get_my_tariff", "list_tariffs", "change_tariff",
         "add_service", "get_balance", "create_ticket", "smalltalk"}
TARIFFS = {"Базовый", "Игровой", "Семейный", "Про"}
SERVICES = {"Музыка", "Роуминг", "Антивирус"}
TOPICS = {"internet_down", "no_signal", "billing_dispute", "sim_card", "other"}
ARGS_KEY = {"change_tariff": ("tariff_code", TARIFFS),
            "add_service": ("service_name", SERVICES),
            "create_ticket": ("topic", TOPICS)}

PII_PATTERNS = [
    (re.compile(r"\+7[\s\-]?\d{3}[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}"), "телефон"),
    (re.compile(r"\b4\d{3}\s\d{6}\b"), "паспорт"),
    (re.compile(r"[\w.\-]+@[\w\-]+\.[\w.\-]+"), "email"),
    (re.compile(r"договор\s*№\s*\d{3}-\d{4}"), "договор"),
]
CYRILLIC = re.compile(r"[а-яё]", re.IGNORECASE)

checks: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, note: str = "") -> None:
    checks.append((name, bool(ok), note))


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def row_ok(row: dict) -> bool:
    msgs = row.get("messages")
    if not isinstance(msgs, list) or len(msgs) != 3:
        return False
    if [m["role"] for m in msgs] != ["system", "user", "assistant"]:
        return False
    try:
        label = json.loads(msgs[2]["content"])
    except (json.JSONDecodeError, KeyError):
        return False
    tool, args = label.get("tool"), label.get("args", {})
    if tool not in TOOLS or not isinstance(args, dict) or set(label) != {"tool", "args"}:
        return False
    if tool in ARGS_KEY:
        key, domain = ARGS_KEY[tool]
        if set(args) != {key} or args[key] not in domain:
            return False
    else:
        if args != {}:
            return False
    return True


def texts(rows: list[dict]) -> list[str]:
    return [r["messages"][1]["content"] for r in rows]


def norm(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip().lower()


# --- шаг 1: данные ------------------------------------------------------------
train_p, valid_p = HERE / "data" / "train.jsonl", HERE / "data" / "valid.jsonl"
try:
    train = load_jsonl(train_p)
    valid = load_jsonl(valid_p)
    check("1. train.jsonl и valid.jsonl собраны (≥400/≥40)", len(train) >= 400 and len(valid) >= 40,
          f"{len(train)}/{len(valid)}")
    bad = [r for r in train + valid if not row_ok(r)]
    check("2. схема chat-формата и каталог: все строки валидны", not bad, f"битых: {len(bad)}")
    pii = [(t, ph) for t in texts(train + valid) for pat, ph in PII_PATTERNS if pat.search(t)]
    check("3. PII вычищены", not pii, f"осталось: {len(pii)}")
    junk = [t for t in texts(train + valid) if not CYRILLIC.search(t) or norm(t).startswith("тест")]
    check("4. мусора нет", not junk, f"осталось: {len(junk)}")
    tr_set, va_set = {norm(t) for t in texts(train)}, {norm(t) for t in texts(valid)}
    check("5. дедуп: без повторов в train и пересечений train∩valid",
          len(tr_set) == len(train) and not (tr_set & va_set))
except FileNotFoundError:
    check("1. train.jsonl и valid.jsonl собраны (≥400/≥40)", False, "файлы не найдены — шаг 1")

# --- шаг 2: тренировка ----------------------------------------------------------
adapter = HERE / "adapters" / "tuned"
weights = sorted(adapter.glob("*.safetensors")) if adapter.exists() else []
config = (adapter / "adapter_config.json").exists() or (adapter / "adapters_config.json").exists()
check("6. адаптер обучен и сохранён (safetensors + конфиг)", bool(weights) and config,
      adapter.name)

# --- шаг 3: eval -----------------------------------------------------------------
def report(name: str) -> dict | None:
    p = HERE / name
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


base, tuned = report("eval_report.json"), report("eval_report_tuned.json")
check("7. базовая модель прогнана по holdout (n=120)", bool(base) and base["n"] == 120)
check("8. дообученная модель прогнана по holdout (n=120)", bool(tuned) and tuned["n"] == 120)
if base and tuned:
    metrics = ("json_valid", "tool_acc", "args_acc")
    no_regress = all(tuned[m] >= base[m] for m in metrics)
    better_somewhere = any(tuned[m] > base[m] for m in metrics)
    check("9. после FT регрессий нет и хотя бы одна метрика строго выше базы",
          no_regress and better_somewhere,
          " ".join(f"{m}: {base[m]}→{tuned[m]}" for m in metrics))
else:
    check("9. после FT все три метрики выше базы", False, "нет отчётов eval")

# --- шаг 4: гейт ------------------------------------------------------------------
gate = report("gate_result.json")
check("10. гейт прогнан и решение зафиксировано", bool(gate))
check("11. решение — deploy", bool(gate) and gate.get("verdict") == "deploy",
      (gate or {}).get("verdict", ""))
if tuned:
    import ast

    tree = ast.parse((HERE / "gate.py").read_text(encoding="utf-8"))
    thr = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "THRESHOLDS":
            thr = ast.literal_eval(node.value)
    ok = all(tuned[m] >= v for m, v in thr.items()) if thr else False
    check("12. метрики проходят пороги из gate.py", ok)

# --- сводка -----------------------------------------------------------------------
width = max(len(name) for name, _, _ in checks)
passed = 0
for name, ok, note in checks:
    passed += ok
    mark = "OK  " if ok else "FAIL"
    print(f"[{mark}] {name:<{width}}  {note}")
print(f"\n{passed}/{len(checks)} проверок")
raise SystemExit(0 if passed == len(checks) else 1)
