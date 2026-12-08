#!/usr/bin/env python3
# (шаг 2, трек NVIDIA / AMD ROCm): LoRA через transformers + peft.
# Один скрипт для обеих карт: torch сам видит устройство (cuda = и NVIDIA, и ROCm).
#
# Запуск: python3 train_hf.py
# Результат: adapters/tuned/ (адаптер) + лог loss по ходу тренировки.
#
# Устройство: cuda, если доступен (NVIDIA/AMD-ROCm), иначе mps (Mac),
# иначе CPU — так скрипт можно «всухую» проверить без карты.
# На 1.7B квантование не нужно: bf16-веса + LoRA-адаптеры — единственное,
# что тренируется, поэтому хватает любой карты от 8 ГБ.
from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForCausalLM, AutoTokenizer

HERE = Path(__file__).resolve().parent
BASE_MODEL = "Qwen/Qwen3-1.7B"


def pick_device() -> str:
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


class ChatDataset(Dataset):
    def __init__(self, path: Path, tok, max_len: int = 512):
        self.rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.tok = tok
        self.max_len = max_len

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, idx: int) -> dict:
        msgs = self.rows[idx]["messages"]
        # Полный текст: prompt + ответ ассистента. Loss считаем только по ответу:
        # токены промпта маскируются -100 в collator.
        full = self.tok.apply_chat_template(
            msgs, tokenize=False, enable_thinking=False)
        prompt = self.tok.apply_chat_template(
            msgs[:2], tokenize=False, add_generation_prompt=True,
            enable_thinking=False)
        full_ids = self.tok(full, add_special_tokens=False)
        prompt_ids = self.tok(prompt, add_special_tokens=False)
        ids = full_ids["input_ids"][-self.max_len:]
        n_prompt = min(len(prompt_ids["input_ids"]), len(ids))
        labels = [-100] * n_prompt + ids[n_prompt:]
        return {"input_ids": ids, "labels": labels}


def collate(batch: list[dict], pad_id: int) -> dict:
    size = max(len(b["input_ids"]) for b in batch)
    input_ids, labels, attn = [], [], []
    for b in batch:
        pad = size - len(b["input_ids"])
        input_ids.append(b["input_ids"] + [pad_id] * pad)
        labels.append(b["labels"] + [-100] * pad)
        attn.append([1] * len(b["input_ids"]) + [0] * pad)
    return {
        "input_ids": torch.tensor(input_ids),
        "labels": torch.tensor(labels),
        "attention_mask": torch.tensor(attn),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=BASE_MODEL)
    ap.add_argument("--data", default=str(HERE / "data"))
    ap.add_argument("--adapter", default=str(HERE / "adapters" / "tuned"))
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--batch-size", type=int, default=4)
    ap.add_argument("--learning-rate", type=float, default=1e-4)
    ap.add_argument("--rank", type=int, default=16, help="ранг LoRA (r)")
    args = ap.parse_args()

    device = pick_device()
    print(f"устройство: {device}")
    tok = AutoTokenizer.from_pretrained(args.model)

    train_ds = ChatDataset(Path(args.data) / "train.jsonl", tok)
    valid_ds = ChatDataset(Path(args.data) / "valid.jsonl", tok)
    coll = lambda b: collate(b, tok.pad_token_id or tok.eos_token_id)
    train_dl = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, collate_fn=coll)
    valid_dl = DataLoader(valid_ds, batch_size=args.batch_size, shuffle=False, collate_fn=coll)

    model = AutoModelForCausalLM.from_pretrained(
        args.model, dtype=torch.float32 if device == "cpu" else torch.bfloat16)
    model.config.use_cache = False
    lora = LoraConfig(
        r=args.rank,
        lora_alpha=args.rank * 2,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                        "gate_proj", "up_proj", "down_proj"],
    )
    model = get_peft_model(model, lora)
    model.print_trainable_parameters()
    # gradient checkpointing: активации не копятся между слоями — память
    # падает в разы ценой пересчёта в backward; для LoRA требуется явный
    # enable_input_require_grads, иначе граф не построится
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    model.to(device)

    optim = torch.optim.AdamW(
        (p for p in model.parameters() if p.requires_grad), lr=args.learning_rate)
    step = 0
    for epoch in range(1, args.epochs + 1):
        model.train()
        for batch in train_dl:
            batch = {k: v.to(device) for k, v in batch.items()}
            loss = model(**batch).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(
                (p for p in model.parameters() if p.requires_grad), 1.0)
            optim.step()
            optim.zero_grad()
            step += 1
            if step % 20 == 0:
                print(f"epoch {epoch} step {step}: train loss {loss.item():.4f}")
        # валидация в конце эпохи
        model.eval()
        losses = []
        with torch.no_grad():
            for batch in valid_dl:
                batch = {k: v.to(device) for k, v in batch.items()}
                losses.append(model(**batch).loss.item())
        print(f"epoch {epoch}: valid loss {sum(losses) / len(losses):.4f}")

    out = Path(args.adapter)
    out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out)
    tok.save_pretrained(out)
    print(f"адаптер сохранён: {out}")


if __name__ == "__main__":
    main()
