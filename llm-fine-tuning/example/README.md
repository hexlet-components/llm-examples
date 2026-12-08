# Пример: дистилляция формата в малую модель (эталон)

Эталонный пройденный путь ДЗ «дистилляция формата»: от шумной выгрузки логов
до решения гейта. Всё локально, без облака. Каждая папка самодостаточна,
`template/` рядом — тот же путь с TODO для самостоятельного прохождения.

## Петля

```text
../data/raw_logs.jsonl ──(1)──► data/train.jsonl + valid.jsonl
                                     │
                                     ▼ (2) тренировка по своему железу
                            adapters/tuned/
                                     │
../data/holdout.jsonl ──(3)──► eval_report.json (база) / eval_report_tuned.json
                                     │
                                     ▼ (4)
                             gate_result.json: deploy / hold
```

## Команды (трек Mac / Apple Silicon)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-mlx.txt

python3 prepare_data.py                 # (1) чистка: 626 → 554, train 499 / valid 55
python3 eval.py --model mlx-community/Qwen3-1.7B-4bit --out eval_report.json
python3 train_mlx.py                    # (2) LoRA ~15 минут на M3 Pro
python3 eval.py --model mlx-community/Qwen3-1.7B-4bit \
                --adapter adapters/tuned --out eval_report_tuned.json
python3 gate.py                         # (4) deploy / hold
python3 smoke.py                        # 12 проверок
```

Трек NVIDIA / AMD — то же с `pip install -r requirements-torch.txt` и
`train_hf.py`; бекенд eval выбирается автоматически (или `--backend hf`).

## Проверено на железе

| Трек | Железо | Статус |
|---|---|---|
| `train_mlx.py` | MacBook Pro M3 Pro 18 GB | проверен полностью (train + eval + gate) |
| `train_hf.py` | MacBook Pro M3 Pro (mps) | проверен полностью (train + eval); это та же ветка кода, что CUDA/ROCm |
| `train_hf.py` | NVIDIA CUDA / AMD ROCm | тот же скрипт на соответствующей сборке torch; на этой машине таких карт нет |

## Что меряем

- **json_valid** — доля ответов, которые парсер читает с первого раза;
- **tool_acc** — выбран верный инструмент (и только поля `tool`/`args`);
- **args_acc** — верный инструмент и точные аргументы (слот из каталога).

База (Qwen3-1.7B-4bit, greedy) ставит формат прилично, но путает домен:
условные просьбы («а на „Игровой“ цены какие? если норм, то переключите»)
уводят её в `get_my_tariff` вместо `change_tariff`, слоты тарифов/услуг
дергаются мимо каталога. После LoRA на 499 примерах модель решает задачу
стабильно — числа в `eval_report*.json`, решение в `gate_result.json`.

## Артефакты

- `data/` — train/valid после чистки (chat-формат JSONL);
- `adapters/tuned/` — LoRA-адаптер MLX-трека; `adapters/tuned-hf/` — PEFT-адаптер
  (для HF-бекенда: `--model Qwen/Qwen3-1.7B --adapter adapters/tuned-hf --backend hf`);
- `eval_report.json`, `eval_report_tuned.json` — метрики до/после;
- `gate_result.json` — решение гейта.

Кросс-проверка стеков: MLX (3 эпохи) — 0.90/0.90, torch+PEFT на mps (1 эпоха) —
0.89/0.88 — тот же датасет даёт сходное качество на независимых реализациях.

## Дополнительно: decision-модель — zero-shot и дообученная (laya_eval.py, train_laya.py)

Четвёртый участник сравнения — не LLM, а специализированная decision-модель
(Laya, mmBERT-энкодер): выбор инструмента и слотов как `choice`-вопросы со
схемой каталога, заданной в рантайме, — один forward pass, калиброванные
вероятности, парсить нечего.

| вариант | тренировка | латентность p50 | tool_acc | args_acc |
|---|---|---|---|---|
| laya-multilingual, zero-shot | нет (схема в рантайме) | 67 мс | 0.592 | 0.592 |
| laya-multilingual + дообучение | 672 item'а, ~7 мин (mps) | 63 мс | 0.808 | 0.808 |
| Qwen3-1.7B база | нет | секунды | 0.575 | 0.300 |
| Qwen3-1.7B + LoRA | 499 примеров, ~15 мин | секунды | 0.902 | 0.902 |

Уроки эксперимента:

- язык criteria — часть инженерии схемы: русские описания 0.59 против
  английских 0.47;
- та же петля «данные → тренировка → калибровка → eval» работает и здесь:
  дообучение (та же выгрузка, 672 item'а, ~7 минут на mps) подняло decision-модель
  с 0.59 до 0.81; после фитинга температур confidence стал рабочим гейтом —
  conf ≥ 0.9 покрывает 86% holdout с точностью 0.922;
- размен с LoRA честный: 0.81 против 0.90 точности, зато на два порядка
  быстрее (63 мс против секунд) и инференс на CPU — ниша «префильтр перед
  LLM» и «дешёвый контур на железе без GPU»;
- ошибки бывают уверенными: один промах пришёл с conf 0.92 — калибровка на
  отложенном срезе не гарантирует края распределения.

```bash
pip install -r requirements-laya.txt
python3 laya_eval.py                       # zero-shot (Router multilingual)
python3 train_laya.py                      # дообучение: ~7 мин на mps, 647 МБ (в git не входит)
python3 laya_eval.py --agent adapters/laya-tuned --out laya_report_tuned.json
```

Отчёты: `laya_report.json` (zero-shot), `laya_report_tuned.json` (после
дообучения) — метрики, латентность, confidence-гейты, разбор ошибок.
