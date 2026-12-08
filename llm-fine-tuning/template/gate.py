#!/usr/bin/env python3
# (шаг 4): гейт — выпускаем дообученную модель или нет?
# Запуск: python3 gate.py --base eval_report.json --tuned eval_report_tuned.json
# Результат: gate_result.json + таблица в консоли.
#
# TODO(шаг 4.1): выставите пороги THRESHOLDS под задачу и будьте готовы
# защитить каждое число. Ориентиры рассуждений:
#   - json_valid: парсер не читает «почти JSON» — каждый промах ломает диалог;
#   - tool_acc: неверный инструмент = неверное действие;
#   - args_acc: неверный слот тарифа/услуги доезжает до бизнес-системы.
# Стартовые значения оставлены, но решение deploy/hold и правда порогов —
# ваше; smoke проверяет, что финальные метрики проходят ваши же пороги.
from __future__ import annotations

import argparse
import json
from pathlib import Path

# Гейт команды (правьте под свою задачу — и защитите выбор перед ревью):
THRESHOLDS = {
    "json_valid": 0.95,
    "tool_acc": 0.85,
    "args_acc": 0.75,
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="eval_report.json")
    ap.add_argument("--tuned", default="eval_report_tuned.json")
    ap.add_argument("--out", default="gate_result.json")
    args = ap.parse_args()

    base = json.loads(Path(args.base).read_text(encoding="utf-8"))
    tuned = json.loads(Path(args.tuned).read_text(encoding="utf-8"))

    print(f"{'метрика':<12}{'база':>8}{'после FT':>10}{'порог':>8}{'вердикт':>10}")
    checks = {}
    for metric, floor in THRESHOLDS.items():
        b, t = base[metric], tuned[metric]
        ok = t >= floor and t >= b  # порог достигнут и регрессии нет
        checks[metric] = {"base": b, "tuned": t, "threshold": floor, "ok": ok}
        print(f"{metric:<12}{b:>8.2f}{t:>10.2f}{floor:>8.2f}{'ПРОШЁЛ' if ok else 'ПРОВАЛ':>10}")

    # Регрессий быть не должно ни по одной метрике; кроме того, дообученная
    # модель обязана хотя бы где-то строго обгонять базу — иначе незачем менять.
    strict_better = any(tuned[m] > base[m] for m in THRESHOLDS)
    verdict = "deploy" if all(c["ok"] for c in checks.values()) and strict_better else "hold"
    result = {"verdict": verdict, "checks": checks,
              "note": "deploy — модель выкатываем на canary; hold — возвращаемся к данным"}
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nрешение: {verdict.upper()} → {args.out}")
    if verdict == "hold":
        print("что смотреть: bad_samples в eval_report_tuned.json — какой класс валится и почему")


if __name__ == "__main__":
    main()
