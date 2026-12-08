# card-pipeline — эталонный пример

Доменная задача «текст поставщика → карточка товара» как приложение
с архитектурой: слои, фоновая обработка через RabbitMQ + Celery,
мульти-агентная петля extractor → generator → critic и тот же пайплайн
как durable workflow на Temporal.

Соответствие файлам практики — в `../practice.md`.

## Что внутри

| Файл | Шаг практики | Что показывает |
|---|---|---|
| `docker-compose.yml` | 0 | postgres + rabbitmq (management UI :15672) + temporal + UI :8233 (профиль `temporal`) |
| `app/core/config.py` | 1 | `pydantic-settings`: LLM/БД/брокер/Temporal в одном `Settings` |
| `app/core/db.py` | 1 | подключение + `schema.sql` (таблица `jobs`) |
| `app/llm/client.py` | 1 | LLM-клиент как слой: таймаут, ретраи 429/5xx, jitter |
| `app/agents/prompts.py` | 1 | три агента (extractor / generator / critic) — промпт как код |
| `app/services/steps.py` | 1-4 | стадии пайплайна; один код для FastAPI, Celery и Temporal |
| `app/services/jobs.py` | 2 | repository: таблица `jobs`, статусная машина, idempotency |
| `app/routers/cards.py` | 1 | `POST /cards` — синхронный вариант (весь пайплайн в запросе) |
| `app/routers/jobs.py` | 2 | `POST /jobs` → очередь, `GET /jobs/{id}` — фоновый вариант |
| `app/workers/celery_app.py` | 2 | Celery на RabbitMQ, `acks_late`, регистрация задач |
| `app/workers/tasks.py` | 2-3 | две таски — две очереди, петля регенерации через брокер |
| `app/temporal/activities.py` | 4 | те же стадии пайплайна как temporal-activities |
| `app/temporal/workflows.py` | 4 | CardWorkflow: цикл, сигналы approve/request_changes, query |
| `app/temporal_worker.py` | 4 | точка входа temporal-воркера |
| `app/routers/workflows.py` | 4 | старт workflow, query статуса, сигналы approve / request-changes |
| `tests/test_pipeline.py` | 1 | пайплайн и ретраи с mock — без LM Studio |

## Запуск

Все команды — из папки примера, venv активирован.

### 0. Окружение (один раз)

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
```

**LLM-провайдер** — любой OpenAI-совместимый API, выбирается в `.env`:

локальная LM Studio (по умолчанию для занятия):

```
LLM_BASE_URL=http://localhost:1234/v1
LLM_API_KEY=lm-studio
LLM_MODEL=<id модели из `curl http://localhost:1234/v1/models`>
```

или облако Z.ai:

```
LLM_BASE_URL=https://api.z.ai/api/paas/v4
LLM_API_KEY=<ключ из кабинета z.ai>
LLM_MODEL=glm-5.3
```

**Порт Postgres.** По умолчанию compose публикует 5432 (и `DATABASE_URL`
на него же). Если 5432 уже занят другой локальной базой — задай оба:

```
PG_PORT=5433
DATABASE_URL=postgresql://card:card@localhost:5433/card
```

### 1. Инфраструктура

```bash
make infra
```

Ожидается: контейнеры `card-pipeline-z2-postgres-1` и
`card-pipeline-z2-rabbitmq-1` в статусе `Up (healthy)`
(`docker ps`). Порты: postgres `5432` (или `PG_PORT`), rabbitmq `5672`,
management UI http://localhost:15672 (card/card).

### 2. Процессы — каждый в отдельном терминале

```bash
make api              # FastAPI на :8000
make worker           # celery-воркер: очереди card.generate + card.critique
make temporal         # temporal server + UI + CLI из docker (:7233, :8233) — для шага 4
make temporal-worker  # temporal-воркер — для шага 4
```

Ожидается:

- `make api` — в логах `Application startup complete` (при старте
  проверяется соединение с БД и применяется `schema.sql`); docs на
  http://localhost:8000/docs
- `make worker` — `celery@... ready`, очереди
  `card.generate, card.critique`, concurrency=1
- `make temporal` — контейнеры `temporal`, `temporal-ui`,
  `temporal-admin-tools` Up; UI http://localhost:8233
- `make temporal-worker` — воркер подключён к `localhost:7233`, очередь
  `card-queue`

## Проверка шагов

**Шаг 1 — синхронный пайплайн** (весь пайплайн внутри одного запроса;
нужен только `make infra` + `make api`):

```bash
curl -s -X POST localhost:8000/cards \
  -H 'Content-Type: application/json' \
  -d '{"supplier_text": "Блендер погружной «МиксерПро 800». Мощность 800 Вт, питание 220 В. 6 скоростей + турбо. Металлическая ножка. Гарантия 12 мес."}'
```

Ожидается: JSON с карточкой — характеристики (extractor), описание
(generator), вердикт критика (critic). Три последовательных LLM-вызова:
локальная модель — десятки секунд, облачная — секунды.

**Шаг 2 — фоновый job** (нужен `make worker`):

```bash
curl -s -X POST localhost:8000/jobs -H 'Content-Type: application/json' \
  -d '{"supplier_text": "Блендер погружной «МиксерПро 800». Мощность 800 Вт, питание 220 В. 6 скоростей + турбо. Металлическая ножка. Гарантия 12 мес."}'
# → {"id":"a1b2c3d4-...","status":"pending"}   — запомните id

sleep 30 && curl -s localhost:8000/jobs/a1b2c3d4-...
```

Ожидается: сначала `pending`/`running`, затем `approved` (или
`rejected`) с готовой карточкой. В терминале воркера — задачи
`generate_card → critique_card`. Очереди живьём:
http://localhost:15672 (card/card).

**Шаг 3 — петля регенерации** (нужен `make worker`): подать «плохой»
текст без характеристик и следить за логами воркера —

```bash
curl -s -X POST localhost:8000/jobs -H 'Content-Type: application/json' \
  -d '{"supplier_text": "Продам блендер, хороший, недорого, звоните"}'
```

Ожидается: цикл `generate_card → critique_card → generate_card → …`
(критик каждый раз находит замечания — нет характеристик), после
исчерпания попыток — статус `rejected`. Это и есть петля через брокер.

**Шаг 4 — Temporal + human-in-the-loop** (нужны `make temporal` +
`make temporal-worker`):

```bash
curl -s -X POST localhost:8000/workflows -H 'Content-Type: application/json' \
  -d '{"supplier_text": "Блендер погружной «МиксерПро 800». Мощность 800 Вт, питание 220 В. 6 скоростей + турбо. Металлическая ножка. Гарантия 12 мес."}'
# → {"id":"card-abc123...","status":"started"}   — запомните id

curl -s localhost:8000/workflows/card-abc123...
# → status: "awaiting human decision" (после генерации + критики)

curl -s -X POST localhost:8000/workflows/card-abc123.../approve
curl -s localhost:8000/workflows/card-abc123.../result
```

Ожидается: `approve` завершает workflow, `result` отдаёт финальную
карточку. Вместо approve можно
`POST .../request-changes` — тогда пройдёт ещё один цикл генерации.
На локальной reasoning-модели генерация идёт минуты — это нормально:
именно для таких долгих пайплайнов и нужен Temporal. Ждите статус
`awaiting human decision` перед сигналом.

История шагов: UI http://localhost:8233 или

```bash
make temporal-show ID=card-abc123...
```

**Тесты (без LLM):**

```bash
pytest
```

Ожидается: все тесты зелёные — пайплайн и ретраи на mock.
