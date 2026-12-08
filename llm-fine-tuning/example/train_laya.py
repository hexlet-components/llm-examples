#!/usr/bin/env python3
# Дообучение decision-модели Laya на своих данных — та же петля, что и у LLM:
# датасет → тренировка → калибровка температур → eval.
#
# Рецепт — официальный fine-tune ноутбук laya (2xT4 DDP), сжатый до одной
# машины: mps (Mac) или CPU вместо CUDA, без DDP. Тренируется энкодер + head
# на кросс-энтропию по опциям-маркерам + policy-gradient с proper scoring
# reward (RLCD). После тренировки — калибровка температур на отложенном
# срезе, чтобы confidence можно было использовать как гейт эскалации.
#
# Запуск:  python3 train_laya.py
# Результат: adapters/laya-tuned/ (model.safetensors + encoder + tokenizer +
# rl_agent_config.json с fitted temperature)
from __future__ import annotations

import argparse
import json
import os
import random
import time
from pathlib import Path

import torch
from transformers import AutoTokenizer
from safetensors.torch import load_file, save_file

from laya.common import build_model, build_sequence, proper_reward, render_options, QTYPES

HERE = Path(__file__).resolve().parent
TRAIN_PATH = HERE / "data" / "train.jsonl"
OUTPUT = HERE / "adapters" / "laya-tuned"
BASE = "convaiinnovations/laya"
MODEL_SUBFOLDER = "multilingual"          # для русского
CALIB_SEED = 20260922                      # сид отложенного среза — как в ноутбуке

# Вопросы и слоты — те же схемы, что в laya_eval.py.
from laya_eval import QUESTIONS, TOOL_SLOT  # noqa: E402


def pick_device() -> str:
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def build_items(train_rows: list[dict], tok, cfg: dict) -> list[dict]:
    """chat-строки → тренировочные items: (state, вопрос, one-hot target)."""
    items: list[dict] = []
    skipped = 0
    for row in train_rows:
        msgs = row["messages"]
        state = msgs[1]["content"]
        gold = json.loads(msgs[2]["content"])
        tool = gold["tool"]
        plans = [("tool", tool)]
        slot_q = TOOL_SLOT.get(tool)
        if slot_q:
            plans.append((slot_q, gold["args"][slot_q]))
        for qid, gold_key in plans:
            qdef = QUESTIONS[qid]
            crit = qdef["criteria"]
            keys = list(crit.keys())
            if gold_key not in keys:
                skipped += 1
                continue
            internal = {"t": "choice", "ins": qdef["instructions"], "crit": crit}
            seq, markers = build_sequence(tok, state, internal,
                                          cfg["max_len"], cfg["head_max_len"])
            k = len(render_options(internal))
            if len(markers) != k or len(markers) != len(keys):
                skipped += 1
                continue
            target = [0.0] * k
            target[keys.index(gold_key)] = 1.0
            items.append({
                "ids": seq,
                "markers": markers,
                "target": target,
                "qtype": QTYPES["choice"],
                "label": keys.index(gold_key),
                "qid": qid,
            })
    return items


def collate(chunk: list[dict], pad_id: int) -> dict:
    n, L = len(chunk), max(len(it["ids"]) for it in chunk)
    kmax = max(len(it["markers"]) for it in chunk)
    ids = torch.full((n, L), pad_id, dtype=torch.long)
    att = torch.zeros((n, L), dtype=torch.long)
    mpos = torch.zeros((n, kmax), dtype=torch.long)
    mmask = torch.zeros((n, kmax), dtype=torch.bool)
    target = torch.zeros((n, kmax), dtype=torch.float32)
    for i, it in enumerate(chunk):
        ids[i, :len(it["ids"])] = torch.tensor(it["ids"])
        att[i, :len(it["ids"])] = 1
        mpos[i, :len(it["markers"])] = torch.tensor(it["markers"])
        mmask[i, :len(it["markers"])] = True
        target[i, :len(it["target"])] = torch.tensor(it["target"])
    return {"input_ids": ids, "attention_mask": att, "marker_pos": mpos,
            "marker_mask": mmask, "target": target,
            "qtype": torch.tensor([it["qtype"] for it in chunk])}


def fit_one_temp(sel: list[tuple[list, list]]) -> float:
    """Калибровка температуры на отложенном срезе (LBFGS, как в ноутбуке)."""
    if len(sel) < 10:
        return 1.0
    kmax = max(len(z) for z, _ in sel)
    Z = torch.full((len(sel), kmax), -1e4)
    T = torch.zeros((len(sel), kmax))
    for i, (z, t) in enumerate(sel):
        Z[i, :len(z)] = torch.tensor(z)
        T[i, :len(t)] = torch.tensor(t, dtype=torch.float32)
    log_t = torch.zeros(1, requires_grad=True)
    opt = torch.optim.LBFGS([log_t], lr=0.1, max_iter=100)

    def closure():
        opt.zero_grad()
        loss = -(T * torch.log_softmax(Z / log_t.exp(), -1)).sum(-1).mean()
        loss.backward()
        return loss

    opt.step(closure)
    return float(torch.clamp(log_t.exp(), 0.1, 10.0).item())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--lr-encoder", type=float, default=2.5e-5)
    ap.add_argument("--lr-head", type=float, default=1e-4)
    ap.add_argument("--output", default=str(OUTPUT))
    args = ap.parse_args()

    device = pick_device()
    print(f"устройство: {device}")

    # --- модель и токенизатор --------------------------------------------
    from huggingface_hub import snapshot_download
    from laya.agent import _fix_tokenizer_config
    model_dir = snapshot_download(BASE)
    _fix_tokenizer_config(model_dir)
    with open(os.path.join(model_dir, MODEL_SUBFOLDER, "rl_agent_config.json")) as f:
        cfg = json.load(f)
    cfg["gradient_checkpointing"] = True
    cfg["max_len"] = 1024
    cfg["head_max_len"] = 256

    tok = AutoTokenizer.from_pretrained(os.path.join(model_dir, MODEL_SUBFOLDER, "tokenizer"))
    model = build_model(cfg, encoder_dir=os.path.join(model_dir, MODEL_SUBFOLDER, "encoder"))
    weights = load_file(os.path.join(model_dir, MODEL_SUBFOLDER, "model.safetensors"))
    model.load_state_dict(weights, strict=True)
    model.encoder.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.head_checkpointing = True
    model.to(device)
    model.train()

    # --- данные: chat-строки → items, отложенный срез под калибровку ------
    train_rows = [json.loads(l) for l in TRAIN_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    all_items = build_items(train_rows, tok, cfg)
    order = list(range(len(all_items)))
    random.Random(CALIB_SEED).shuffle(order)
    n_calib = max(10, min(100, len(all_items) // 10))
    calib_items = [all_items[i] for i in sorted(order[:n_calib])]
    train_items = [all_items[i] for i in sorted(order[n_calib:])]
    print(f"items: {len(all_items)} (train {len(train_items)} / калибровка {len(calib_items)})")

    enc_params = [p for n, p in model.named_parameters() if "encoder." in n]
    head_params = [p for n, p in model.named_parameters() if "encoder." not in n]
    optimizer = torch.optim.AdamW([
        {"params": enc_params, "lr": args.lr_encoder},
        {"params": head_params, "lr": args.lr_head},
    ], weight_decay=0.01)

    EPOCHS, GROUP_SIZE = args.epochs, 4
    SIGMA_START, SIGMA_END = 0.4, 0.1
    pad_id = tok.pad_token_id if tok.pad_token_id is not None else tok.sep_token_id
    mask_dev = device
    t0 = time.time()

    for epoch in range(1, EPOCHS + 1):
        random.Random(42 + epoch).shuffle(train_items)
        epoch_loss, n_batches = 0.0, 0
        optimizer.zero_grad(set_to_none=True)
        sigma = SIGMA_START + (SIGMA_END - SIGMA_START) * (epoch - 1) / max(1, EPOCHS - 1)

        for b_idx in range(0, len(train_items), args.batch):
            chunk = train_items[b_idx:b_idx + args.batch]
            if not chunk:
                continue
            batch = collate(chunk, pad_id)
            logits, _ = model(
                batch["input_ids"].to(device),
                batch["attention_mask"].to(device),
                batch["marker_pos"].to(device),
                batch["marker_mask"].to(device),
                batch["qtype"].to(device),
            )
            logits = logits.float()
            mask = batch["marker_mask"].to(mask_dev)
            k = mask.sum(-1, keepdim=True).float()
            target = batch["target"].to(device)

            # policy gradient: GROUP_SIZE зашумлённых политик, baseline по группе
            eps = torch.randn((GROUP_SIZE,) + logits.shape, device=logits.device) * sigma * mask
            eps = (eps - eps.sum(-1, keepdim=True) / k) * mask
            z = logits.detach().unsqueeze(0) + eps
            q = torch.softmax(z.masked_fill(~mask, -1e4), -1)
            with torch.no_grad():
                r = proper_reward(q, target.unsqueeze(0), batch["qtype"].to(device), mask,
                                  w_sph=0.75, w_rps=1.0)
                adv = r - r.mean(0, keepdim=True)
                adv = adv / (adv.std() + 1e-6)
            logp = -(((z - logits.unsqueeze(0)) ** 2) * mask).sum(-1) / (2 * sigma ** 2)
            loss_rl = -(adv * logp).mean()
            loss_ce = -(target * torch.log_softmax(logits.masked_fill(~mask, -1e4), -1)).sum(-1).mean()
            loss = loss_rl + loss_ce

            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
            epoch_loss += loss.item()
            n_batches += 1
            if n_batches % 20 == 0:
                print(f"  эпоха {epoch} шаг {n_batches}: loss {loss.item():.4f} (ce {loss_ce.item():.4f}) reward {r.mean().item():.3f}")

        print(f"эпоха {epoch}/{EPOCHS}: loss {epoch_loss / max(1, n_batches):.4f} · {time.time() - t0:.0f}s")

    # --- калибровка температур на отложенном срезе ------------------------
    print("калибровка temperatures на отложенном срезе…")
    model.eval()
    calib_preds = []
    with torch.no_grad():
        for c_idx in range(0, len(calib_items), args.batch):
            cb = collate(calib_items[c_idx:c_idx + args.batch], pad_id)
            l_sub, _ = model(
                cb["input_ids"].to(device), cb["attention_mask"].to(device),
                cb["marker_pos"].to(device), cb["marker_mask"].to(device),
                cb["qtype"].to(device))
            l_np = l_sub.float().cpu().numpy()
            for r_i, it in enumerate(calib_items[c_idx:c_idx + args.batch]):
                kk = len(it["markers"])
                calib_preds.append((it["qtype"], l_np[r_i, :kk], it["target"]))

    fitted = 1.2
    try:
        fitted = fit_one_temp([(z, t) for qt, z, t in calib_preds if qt == QTYPES["choice"]])
        print(f"fitted temperature (choice): {fitted:.3f}")
    except Exception as e:  # noqa: BLE001 — запасной путь как в ноутбуке
        print("temperature fitting fallback:", e)

    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    sd = {k: v.half().contiguous().cpu() for k, v in model.state_dict().items()}
    save_file(sd, out / "model.safetensors")
    model.encoder.config.save_pretrained(out / "encoder")
    tok.save_pretrained(out / "tokenizer")
    cfg["fine_tuned"] = True
    cfg["temperature"] = [fitted, 1.2, 1.2]
    cfg.pop("temperature_by_options", None)
    with open(out / "rl_agent_config.json", "w") as f:
        json.dump(cfg, f, indent=2)
    print(f"модель сохранена: {out} · всего {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
