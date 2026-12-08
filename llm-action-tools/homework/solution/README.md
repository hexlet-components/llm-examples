# Эталон решения

Полная реализация TODO 1–7 из основного README: контракт с пятью
кодами ошибок и подсказками в `to_tool_result()`, prepare_transfer с
точкой перехвата (ActionError → ответ инструмента, инфраструктура —
проброс), подтверждение-state machine с TTL и `take_expired`,
идемпотентный execute (дубль подавлен, неудача не заперта), retry на
оркестраторе и цикл хода с «да — что да?». Каркас (`config.py`,
`cli.py`, `bank.py`, `audit.py`, `smoke.py`) — тот же, что в шаблоне.

Запуск (из папки ДЗ, `.env` — общий):

```bash
cd homework
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
cd solution
python -m agent.smoke               # 6/6 ✓
python -m agent.cli --script all    # 8/8 ✓
python -m agent.cli --token anna    # живой диалог (/fail, /expire, /audit, /reset)
```
