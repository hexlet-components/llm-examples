#!/usr/bin/env python3
# Эксперимент: decision-модель (laya-multilingual, zero-shot) на том же holdout.
# Скоринг тот же, что в eval.py: tool_acc (выбор инструмента) и args_acc
# (инструмент + точные слоты). json_valid у decision-модели тривиален —
# типизированный ответ, не текст, поэтому фиксируем 1.0 и меряем латентность.
#
# Запуск: python3 laya_eval.py [--limit N] [--out laya_report.json]
from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOLDOUT_DEFAULT = HERE.parent / "data" / "holdout.jsonl"

# Та же схема каталога, что в SYSTEM-промпте eval.py, — но как criteria
# choice-вопросов: пространство ответов задаётся в рантайме, без тренировки.
# Нюанс, проверенный на этом holdout: язык criteria — часть инженерии схемы.
# Русские описания дают 0.59 tool_acc, английские — 0.47 (модель multilingual,
# но критерии domain-описаний на языке задачи работают лучше).
QUESTIONS = {
    "tool": {
        "type": "choice",
        "instructions": "Какой инструмент поддержки должен обработать это сообщение клиента?",
        "criteria": {
            "get_my_tariff": "клиент спрашивает про свой текущий тариф или план",
            "list_tariffs": "клиент спрашивает, какие тарифы есть, хочет список или сравнение",
            "change_tariff": "клиент хочет перейти на другой тариф",
            "add_service": "клиент хочет подключить дополнительную услугу или опцию",
            "get_balance": "клиент спрашивает про баланс, остаток денег на счету",
            "create_ticket": "клиент сообщает о проблеме, нужна заявка в поддержку",
            "smalltalk": "приветствие, благодарность, прощание или другой разговор не по делу",
        },
    },
    "tariff_code": {
        "type": "choice",
        "instructions": "Какой тариф упоминает клиент?",
        "criteria": {
            "Базовый": "базовый тариф, минимальный набор услуг",
            "Игровой": "игровой тариф с безлимитами на игры",
            "Семейный": "семейный тариф, общий на несколько номеров",
            "Про": "архивный тариф, недоступен для подключения",
        },
    },
    "service_name": {
        "type": "choice",
        "instructions": "Какую услугу упоминает клиент?",
        "criteria": {
            "Музыка": "музыкальный сервис",
            "Роуминг": "роуминг в поездках за границу",
            "Антивирус": "антивирусная защита",
        },
    },
    "topic": {
        "type": "choice",
        "instructions": "О чём проблема клиента?",
        "criteria": {
            "internet_down": "мобильный интернет не работает или пропал",
            "no_signal": "нет сети или проблемы с покрытием",
            "billing_dispute": "неверные или неожиданные списания, спор по счёту",
            "sim_card": "сим-карта сломалась, не активируется или нужна замена",
            "other": "всё остальное, что не подходит под темы выше",
        },
    },
}

# tool → какой вопрос даёт его аргумент; у остальных args пуст.
TOOL_SLOT = {"change_tariff": "tariff_code", "add_service": "service_name",
             "create_ticket": "topic"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--holdout", default=str(HOLDOUT_DEFAULT))
    ap.add_argument("--agent", default=None,
                    help="локальная папка дообученной модели (train_laya.py); "
                         "по умолчанию — Router multilingual (zero-shot)")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--out", default=str(HERE / "laya_report.json"))
    args = ap.parse_args()

    if args.agent:
        import torch
        import laya
        dev = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
        print(f"загрузка дообученной модели {args.agent} ({dev})…")
        t0 = time.time()
        agent = laya.Agent(args.agent, device=dev)
        print(f"  готово за {time.time() - t0:.0f}s")

        def predict(text: str, questions: dict) -> dict:
            return agent.predict(text, questions)

        model_label = f"laya-multilingual + fine-tune ({args.agent})"
    else:
        from laya import Router
        print("загрузка Router(preload=True)…")
        t0 = time.time()
        router = Router(preload=True)
        print(f"  готово за {time.time() - t0:.0f}s")

        def predict(text: str, questions: dict) -> dict:
            return router.predict(text, questions, model="multilingual")

        model_label = "convaiinnovations/laya (multilingual, zero-shot)"

    rows = [json.loads(l) for l in Path(args.holdout)
            .read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.limit:
        rows = rows[: args.limit]

    n = len(rows)
    tool_hits = args_hits = 0
    per_tool: dict[str, list[int]] = {}
    latencies: list[float] = []
    samples_bad: list[dict] = []
    conf_pairs: list[tuple[float, bool]] = []  # (confidence, tool_ok)

    for i, row in enumerate(rows):
        msgs = row["messages"]
        gold = json.loads(msgs[2]["content"])
        text = msgs[1]["content"]
        t0 = time.time()
        res = predict(text, QUESTIONS)
        latencies.append((time.time() - t0) * 1000)
        pred_tool = res["answers"]["tool"]["choice"]
        pred_args: dict = {}
        slot = TOOL_SLOT.get(pred_tool)
        if slot:
            pred_args[slot] = res["answers"][slot]["choice"]
        tool_ok = pred_tool == gold["tool"]
        args_ok = tool_ok and pred_args == gold["args"]
        tool_hits += tool_ok
        args_hits += args_ok
        conf_pairs.append((res["answers"]["tool"].get("confidence") or 0.0, tool_ok))
        per_tool.setdefault(gold["tool"], [0, 0])
        per_tool[gold["tool"]][1] += 1
        per_tool[gold["tool"]][0] += tool_ok
        if not tool_ok and len(samples_bad) < 5:
            samples_bad.append({"text": text, "gold": gold,
                                "pred": {"tool": pred_tool, "args": pred_args},
                                "confidence": res["answers"]["tool"].get("confidence")})
        if (i + 1) % 20 == 0:
            print(f"  {i + 1}/{n}: tool={tool_hits / (i + 1):.2f} args={args_hits / (i + 1):.2f}")

    lat_sorted = sorted(latencies)
    # Confidence-гейт: что если доверять ответу только при высокой уверенности?
    # coverage — доля сообщений выше порога, их точность — цена вопроса.
    gates = {}
    for thr in (0.5, 0.7, 0.9):
        hi = [(c, ok) for c, ok in conf_pairs if c >= thr]
        gates[str(thr)] = {
            "coverage": round(len(hi) / n, 3),
            "accuracy": round(sum(ok for _, ok in hi) / len(hi), 3) if hi else None,
        }
    mean_conf_ok = sum(c for c, ok in conf_pairs if ok) / max(1, sum(ok for _, ok in conf_pairs))
    mean_conf_bad = sum(c for c, ok in conf_pairs if not ok) / max(1, sum(1 for _, ok in conf_pairs if not ok))
    report = {
        "model": model_label,
        "n": n,
        "json_valid": 1.0,  # типизированный ответ — парсить нечего
        "tool_acc": round(tool_hits / n, 4),
        "args_acc": round(args_hits / n, 4),
        "latency_ms_p50": round(lat_sorted[n // 2]),
        "latency_ms_p95": round(lat_sorted[int(n * 0.95)]),
        "confidence_gate": gates,
        "mean_confidence_correct": round(mean_conf_ok, 3),
        "mean_confidence_wrong": round(mean_conf_bad, 3),
        "tool_acc_per_class": {t: round(h / c, 3) for t, (h, c) in sorted(per_tool.items())},
        "bad_samples": samples_bad,
    }
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "bad_samples"},
                     ensure_ascii=False, indent=2))
    print(f"отчёт: {args.out}")
    if samples_bad:
        print("\nразбор ошибок:")
        for s in samples_bad:
            print(f"  {s['text'][:60]!r} — gold {s['gold']['tool']}, pred {s['pred']['tool']} (conf {s.get('confidence')})")


if __name__ == "__main__":
    main()
