#!/usr/bin/env python3
# (шаг 3): гоняем модель (базовую или с адаптером) по holdout и меряем.
#
# Бекенд выбирается автоматически: mlx, если установлен mlx-lm (Mac);
# иначе transformers (NVIDIA/AMD/CPU). Скортинг общий, метрики детерминированы
# (greedy-генерация, temp=0).
#
# Запуск:
#   python3 eval.py --model mlx-community/Qwen3-1.7B-4bit                    # база
#   python3 eval.py --model mlx-community/Qwen3-1.7B-4bit \
#                   --adapter adapters/tuned --out eval_report_tuned.json    # после
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOLDOUT_DEFAULT = HERE.parent / "data" / "holdout.jsonl"
MAX_TOKENS = 128

TOOLS = {"get_my_tariff", "list_tariffs", "change_tariff",
         "add_service", "get_balance", "create_ticket", "smalltalk"}


def pick_backend(backend: str) -> str:
    if backend != "auto":
        return backend
    try:
        import mlx_lm  # noqa: F401
        return "mlx"
    except ImportError:
        return "hf"


# --- бекенды: каждый возвращает строку ответа на chat-сообщения -------------

_MLX_CACHE: dict = {}


def generate_mlx(messages: list[dict], model_id: str, adapter: str | None) -> str:
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler
    key = (model_id, adapter)
    if key not in _MLX_CACHE:
        _MLX_CACHE[key] = load(model_id, adapter_path=adapter)
    model, tok = _MLX_CACHE[key]
    prompt = tok.apply_chat_template(
        messages, add_generation_prompt=True, enable_thinking=False)
    # greedy: sampler с temp=0 — детерминированная генерация
    return generate(model, tok, prompt=prompt, max_tokens=MAX_TOKENS,
                    sampler=make_sampler(temp=0.0))


_HF_CACHE: dict = {}


def generate_hf(messages: list[dict], model_id: str, adapter: str | None) -> str:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    key = (model_id, adapter)
    if key not in _HF_CACHE:
        if torch.cuda.is_available():
            dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
            model = AutoModelForCausalLM.from_pretrained(model_id, dtype=dtype, device_map="auto")
        else:  # mps / cpu: device_map не используем — на mps он нестабилен
            dtype = torch.bfloat16 if torch.backends.mps.is_available() else torch.float32
            model = AutoModelForCausalLM.from_pretrained(model_id, dtype=dtype)
            model = model.to("mps" if torch.backends.mps.is_available() else "cpu")
        if adapter:
            model = PeftModel.from_pretrained(model, adapter)
        model.eval()
        tok = AutoTokenizer.from_pretrained(model_id)
        _HF_CACHE[key] = (model, tok)
    model, tok = _HF_CACHE[key]
    text = tok.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    inputs = tok(text, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=MAX_TOKENS, do_sample=False)
    return tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)


# --- скоринг -----------------------------------------------------------------

def score_prediction(raw: str, gold: dict) -> tuple[bool, bool, bool]:
    """(json_valid, tool_ok, args_ok); args_ok возможен только при первых двух."""
    try:
        pred = json.loads(raw.strip())
        assert isinstance(pred, dict)
    except (json.JSONDecodeError, AssertionError):
        return False, False, False
    tool_ok = pred.get("tool") == gold["tool"] and set(pred) == {"tool", "args"}
    args_ok = tool_ok and isinstance(pred.get("args"), dict) \
        and pred["args"] == gold["args"]
    return True, tool_ok, args_ok


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="HF repo или локальная папка модели")
    ap.add_argument("--adapter", default=None, help="папка LoRA-адаптера (после тренировки)")
    ap.add_argument("--holdout", default=str(HOLDOUT_DEFAULT))
    ap.add_argument("--limit", type=int, default=None, help="взять первые N примеров")
    ap.add_argument("--backend", choices=["auto", "mlx", "hf"], default="auto")
    ap.add_argument("--out", default="eval_report.json")
    args = ap.parse_args()

    backend = pick_backend(args.backend)
    generate = generate_mlx if backend == "mlx" else generate_hf
    print(f"бекенд: {backend}; модель: {args.model}; адаптер: {args.adapter or '—'}")

    rows = [json.loads(l) for l in Path(args.holdout).read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.limit:
        rows = rows[: args.limit]

    n = len(rows)
    jv = tool_hits = args_hits = 0
    per_tool = {t: [0, 0] for t in TOOLS}  # tool → [попал, всего]
    samples_bad: list[dict] = []

    for i, row in enumerate(rows):
        msgs = row["messages"]
        gold = json.loads(msgs[2]["content"])
        raw = generate(msgs[:2], args.model, args.adapter)
        j, t, a = score_prediction(raw, gold)
        jv += j
        tool_hits += t
        args_hits += a
        per_tool[gold["tool"]][1] += 1
        per_tool[gold["tool"]][0] += t
        if not (j and t) and len(samples_bad) < 5:
            samples_bad.append({"text": msgs[1]["content"], "gold": gold, "pred": raw[:200]})
        if (i + 1) % 20 == 0:
            print(f"  {i + 1}/{n}: json={jv / (i + 1):.2f} tool={tool_hits / (i + 1):.2f} args={args_hits / (i + 1):.2f}")

    report = {
        "model": args.model,
        "adapter": args.adapter,
        "backend": backend,
        "n": n,
        "json_valid": round(jv / n, 4),
        "tool_acc": round(tool_hits / n, 4),
        "args_acc": round(args_hits / n, 4),
        "tool_acc_per_class": {t: (round(h / c, 3) if c else None) for t, (h, c) in sorted(per_tool.items())},
        "bad_samples": samples_bad,
    }
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("bad_samples",)},
                     ensure_ascii=False, indent=2))
    print(f"отчёт: {args.out}")


if __name__ == "__main__":
    main()
