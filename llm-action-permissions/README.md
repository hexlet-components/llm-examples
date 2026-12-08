# Права и безопасность действий

Контур ассистента оператора связи с токенами вызова, двумя барьерами и проверкой прав у владельца данных.

| Каталог | Что внутри |
| --- | --- |
| [`live-coding/template/`](live-coding/template/) | контур с четырьмя функциями прав в `TODO` |
| [`live-coding/example/`](live-coding/example/) | готовый контур |
| [`policies/`](policies/) | те же правила в виде сервиса политик на Dogwood |

Каталоги нужны к урокам «Токен вызова», «Два барьера, проверка у владельца данных и язык политик», «Сквозной сценарий» и к практике «Права и барьеры по шагам».

Smoke-проверка работает без модели, но ей нужен запущенный контур.

```bash
cd live-coding/example
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env
.venv/bin/python contour.py &
.venv/bin/python smoke.py
```
