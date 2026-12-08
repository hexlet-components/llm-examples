# Инструменты действий. Контракты, подтверждения, идемпотентность и аудит

Ассистент банка переводит деньги с подтверждением, повтором и аудитом.

| Каталог | Что внутри |
| --- | --- |
| [`live-coding/`](live-coding/) | разбор кода на TypeScript, `template/` с `TODO` и готовый `example/` |
| [`homework/`](homework/) | практика на Python, заготовки `agent/hw_*.py` с `TODO` |
| [`homework/solution/`](homework/solution/) | решение практики для самопроверки |

Каталоги нужны к урокам «Контракт действия», «Разбор кода: перевод в чате банка» и к практике «Ассистент банка с подтверждением, повтором и аудитом».

Smoke-проверки работают без модели.

```bash
cd homework/solution
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m agent.smoke
```
