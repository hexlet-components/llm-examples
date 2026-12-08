#!/usr/bin/env python3
# (шаг 2, трек Mac/Apple Silicon): LoRA через mlx-lm.
# Запуск: python3 train_mlx.py
# Результат: adapters/tuned/ (адаптер) + лог loss по ходу тренировки.
#
# Скрипт — тонкая обёртка над `mlx_lm lora`: те же аргументы можно запускать
# из терминала. Модель 4-битная (квантизованная), поэтому это честный QLoRA:
# в trainable попадают только LoRA-слои, память ~2 ГБ.
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE_MODEL = "mlx-community/Qwen3-1.7B-4bit"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=BASE_MODEL)
    ap.add_argument("--data", default=str(HERE / "data"), help="папка с train.jsonl/valid.jsonl")
    ap.add_argument("--adapter", default=str(HERE / "adapters" / "tuned"))
    ap.add_argument("--iters", type=int, default=300)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--learning-rate", type=float, default=1e-4)
    ap.add_argument("--num-layers", type=int, default=16, help="сколько слоёв получить LoRA (из 28)")
    args = ap.parse_args()

    Path(args.adapter).mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, "-m", "mlx_lm", "lora",
        "--train",
        "--fine-tune-type", "lora",
        "--model", args.model,
        "--data", args.data,
        "--adapter-path", args.adapter,
        "--iters", str(args.iters),
        "--batch-size", str(args.batch_size),
        "--learning-rate", str(args.learning_rate),
        "--num-layers", str(args.num_layers),
        "--max-seq-length", "512",
        "--mask-prompt",                 # loss только по ответу ассистента
        "--steps-per-report", "20",
        "--steps-per-eval", "50",
        "--val-batches", "-1",           # вся валидация каждый раз
        "--save-every", "100",
        "--seed", "42",
    ]
    print("Запуск:", " ".join(cmd))
    raise SystemExit(subprocess.call(cmd))


if __name__ == "__main__":
    main()
