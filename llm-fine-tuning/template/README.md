# Шаблон: дистилляция формата в малую модель

Локальное дообучение LoRA на задаче классификатора обращений: из шумной
выгрузки логов — датасет, из датасета — модель, из метрик до/после — решение
гейта. Рядом лежит `example/` — эталонный пройденный путь для сверки.

## Установка

```bash
python -m venv .venv && source .venv/bin/activate
# Mac (Apple Silicon):
pip install -r requirements-mlx.txt
# NVIDIA: pip install torch --index-url https://download.pytorch.org/whl/cu126
# AMD:    pip install torch --index-url https://download.pytorch.org/whl/rocm6.4
# затем:   pip install -r requirements-torch.txt
```

## Порядок работы

| Шаг | Файл | Что ваше |
|---|---|---|
| 1 | `prepare_data.py` | TODO(шаг 1.1)–(шаг 1.5): диалекты, мусор, каталог, PII, дедуп, сплит |
| 2 | `train_mlx.py` (Mac) или `train_hf.py` (NVIDIA/AMD) | готовые; подобрать `--iters`, глядя на valid loss (задача выучивается за десятки шагов) |
| 3 | `eval.py` | TODO(шаг 3.1): скоринг `score_prediction` |
| 4 | `gate.py` | TODO(шаг 4.1): пороги и защита каждого числа |

```bash
python3 prepare_data.py
python3 eval.py --model mlx-community/Qwen3-1.7B-4bit --out eval_report.json   # база
python3 train_mlx.py            # или python3 train_hf.py — по железу
python3 eval.py --model mlx-community/Qwen3-1.7B-4bit \
                --adapter adapters/tuned --out eval_report_tuned.json
python3 gate.py
python3 smoke.py                # 12 проверок — исполняемая спецификация задания
```

Без своего железа шаги 1, 3, 4 выполняются на готовых адаптерах из `example/`:
`adapters/tuned` (MLX) или `adapters/tuned-hf` (HF: `--backend hf`, модель
`Qwen/Qwen3-1.7B`).

Проверить себя по ходу: `python3 smoke.py` — проверки сгруппированы по шагам,
каждая сформулирована как требование.
