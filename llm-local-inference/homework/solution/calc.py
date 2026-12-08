"""Эталон Части 2. Калькулятор бюджета нагрузки.

Запуск: python solution/calc.py --model-card qwen3-8b --quant Q4_K_M --memory-gb 24
"""

import argparse
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8")  # консоль Windows: «→» и «ток/с» в cp1251 не печатаются

MODEL_CARDS = {
    "qwen3-8b":  {"P": 8.2,  "L": 36, "H_kv": 8, "d_head": 128, "ctx_native": 32768},
    "qwen3-14b": {"P": 14.8, "L": 40, "H_kv": 8, "d_head": 128, "ctx_native": 32768},
    "qwen3-4b":  {"P": 4.0,  "L": 36, "H_kv": 8, "d_head": 128, "ctx_native": 32768},
}

QUANT_BYTES = {"FP16": 2.0, "Q8_0": 1.06, "Q6_K": 0.82, "Q5_K_M": 0.68, "Q4_K_M": 0.61}
KV_BYTES = {"fp16": 2.0, "q8_0": 1.0, "q4_0": 0.5}

ACTIVATIONS_GB = 1.0
OVERHEAD_GB = 0.8
SAFETY_MARGIN = 0.20

WINDOWS = [8192, 16384, 32768]
SLOTS = [1, 2, 4]

GIB = 1024 ** 3


def kv_per_token_mb(card: dict, kv_b: float) -> float:
    v_bytes = 2 * card["L"] * card["H_kv"] * card["d_head"] * kv_b
    return v_bytes / (1024 * 1024)


def weights_gb(card: dict, quant: str) -> float:
    return card["P"] * QUANT_BYTES[quant]


def memory_gb(card: dict, quant: str, ctx_tokens: int, slots: int, kv_b: float) -> float:
    kv = kv_per_token_mb(card, kv_b) * ctx_tokens * slots / 1024  # ГБ (МБ/1024)
    return weights_gb(card, quant) + kv + ACTIVATIONS_GB + OVERHEAD_GB


def max_clients(memory_budget_gb: float, card: dict, quant: str, ctx_tokens: int, kv_b: float) -> int:
    per_client_mb = kv_per_token_mb(card, kv_b) * ctx_tokens
    fixed = weights_gb(card, quant) + ACTIVATIONS_GB + OVERHEAD_GB
    return int((memory_budget_gb - fixed) * 1024 / per_client_mb)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-card", default="qwen3-8b", choices=sorted(MODEL_CARDS))
    parser.add_argument("--quant", default="Q4_K_M", choices=sorted(QUANT_BYTES))
    parser.add_argument("--memory-gb", type=float, default=24.0, help="VRAM (GPU) или RAM (CPU-сервер)")
    parser.add_argument("--kv", default="fp16", choices=sorted(KV_BYTES))
    args = parser.parse_args()

    card = MODEL_CARDS[args.model_card]
    kv_b = KV_BYTES[args.kv]
    budget = args.memory_gb

    v = kv_per_token_mb(card, kv_b)
    print(f"модель: {args.model_card}  квант: {args.quant} ({QUANT_BYTES[args.quant]} Б/вес)")
    print(f"карточка: P={card['P']}B  L={card['L']}  H_kv={card['H_kv']}  d_head={card['d_head']}  "
          f"ctx_native={card['ctx_native']}")
    print(f"KV: {args.kv}  →  v = {v:.3f} МБ/токен")
    print(f"железо: {budget:.0f} ГБ   A={ACTIVATIONS_GB} ГБ   O={OVERHEAD_GB} ГБ   запас {SAFETY_MARGIN:.0%}")
    print()

    header = "M, ГБ        " + "".join(f"{'окно ' + str(w // 1024) + 'k':>10}" for w in WINDOWS)
    print(header)
    for s in SLOTS:
        row = f"{s} слот(а)    "
        for w in WINDOWS:
            m = memory_gb(card, args.quant, w, s, kv_b)
            row += f"{m:>12.1f}"
        print(row)
    print()

    safe_budget = budget * (1 - SAFETY_MARGIN)
    print("N_max клиентов (с запасом 20%):")
    for w in WINDOWS:
        if w > card["ctx_native"]:
            continue
        n = max_clients(safe_budget, card, args.quant, w, kv_b)
        m1 = memory_gb(card, args.quant, w, 1, kv_b)
        print(f"  окно {w // 1024:>2}k: N_max = {n:>2}   (M одного клиента = {m1:.1f} ГБ)")

    print()
    print("Проверка на практике — Часть 3: подними сервер с этим числом слотов и запусти")
    print(f"  python load.py --clients <N_max> --label {args.quant.lower()}")


if __name__ == "__main__":
    main()
