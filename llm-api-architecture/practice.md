# Практика. Архитектура: слои, брокер, мульти-агенты, Temporal

**Цель:** превратить одиночный скрипт с агентом в приложение с архитектурой. Один и тот же пайплайн — три агента (extractor → generator → critic с петлёй регенерации) — мы проведём через три runtime: синхронный эндпоинт, фоновая обработка через RabbitMQ + Celery и durable workflow на Temporal. Код пайплайна при этом не меняется — это и есть главный урок занятия.

**Стек практики:** Python 3.12 · OpenAI Agents SDK · FastAPI · PostgreSQL · RabbitMQ + Celery · Temporal (`temporalio`) · LM Studio на `:1234`.

**Что вынесем на демо:** (1) слои вместо «всё в роутере», (2) retry на уровне LLM-клиента, (3) задача → очередь → воркер → таблица `jobs`, (4) два агента в двух очередях общаются через сообщения, (5) workflow, который «спит» до сигнала человека сутками и не теряет прогресс при падении.

Готовый код всех шагов — в [`example/`](example/). Каркас с TODO — в [`template/`](template/).

---

## 0. Что нужно заранее

- Python 3.12, LM Studio запущен на `:1234`, модель загружена (`curl http://localhost:1234/v1/models` → `id`).
- Docker (postgres + rabbitmq поднимем compose-файлом).
- Temporal поднимается тем же compose-файлом (профиль `temporal`: сервер на `:7233`, UI на `:8233`, CLI в контейнере `temporal-admin-tools`) — локальная установка не нужна.

**Порты** (все должны быть свободны):

| Сервис | Порт | Что там |
|---|---|---|
| FastAPI | 8000 | наше API |
| LM Studio | 1234 | OpenAI-compatible LLM |
| PostgreSQL | 5432 | таблица `jobs` |
| RabbitMQ | 5672 | брокер |
| RabbitMQ UI | 15672 | очереди глазами (card/card) |
| Temporal Server | 7233 | gRPC |
| Temporal UI | 8233 | истории workflow |

**Каркас репозитория** (`template/` или руками):

```
card-pipeline/
├── docker-compose.yml      # postgres + rabbitmq
├── schema.sql              # таблица jobs
├── Makefile                # запуск процессов
├── requirements.txt
├── .env.example
└── app/
    ├── main.py             # FastAPI app
    ├── schemas.py          # CardDraft, SupplierFacts, CritiqueReport
    ├── core/
    │   ├── config.py       # pydantic-settings
    │   ├── logging.py      # structlog
    │   └── db.py           # psycopg + schema.sql
    ├── agents/prompts.py   # три агента в своём слое
    ├── llm/client.py       # LLM-клиент с ретраями
    ├── services/
    │   ├── steps.py        # extract/generate/critique + run_pipeline
    │   └── jobs.py         # таблица jobs: статусы, idempotency
    ├── routers/
    │   ├── cards.py        # POST /cards (синхронный вариант)
    │   ├── jobs.py         # POST /jobs, GET /jobs/{id}
    │   └── workflows.py    # Temporal: старт, query, сигналы
    ├── workers/
    │   ├── celery_app.py   # Celery на RabbitMQ
    │   └── tasks.py        # generate_card / critique_card
    └── temporal/
        ├── activities.py   # стадии как activities
        └── workflows.py    # CardWorkflow
```

**Окружение:**

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt   # + pytest httpx pytest-asyncio для тестов
cp .env.example .env              # впиши LLM_MODEL из /v1/models
docker compose up -d              # postgres + rabbitmq
```

**Makefile** (чтобы не печатать длинные команды; процессы — каждый в своём терминале):

```makefile
infra:
	docker compose up -d
api:
	uvicorn app.main:app --reload --port 8000
worker:
	celery -A app.workers.celery_app worker -Q card.generate,card.critique --concurrency=1 -l info
temporal:
	docker compose --profile temporal up -d
temporal-worker:
	python -m app.temporal_worker
```

---

## 1. Слои + LLM-клиент: синхронный эндпоинт

Начинаем с простейшего варианта — один запрос, весь пайплайн внутри него. Но теперь код разложен по слоям, и LLM-вызов обёрнут в клиент с retry-политикой.

### 1.1 Схемы — контракты между агентами

**Что здесь важно:** это не только structured output агентов — это **контракты между компонентами**. Extractor возвращает `SupplierFacts`, и неважно, кто его вызвал: роутер, celery-таска или temporal-activity. Контракт один — runtime'ы разные.

### 1.3 Агенты переезжают в свой слой

Три агента вместо одного: деление труда — extractor не пишет продающий текст, critic не генерирует. Каждый промпт узкий → меньше галлюцинаций, каждый агент тестируется отдельно.

### 1.4 LLM-клиент: retry-политика в одном месте

**Что здесь происходит:**

- Ретраится только **вызов LLM** — не бизнес-задача. Повтор всей задачи — работа очереди (шаг 2) и workflow (шаг 4). Это две разные проблемы: сеть флуктуирует (ретрай через секунду спасает) vs логика упала (нужно решать выше).
- Экспоненциальная задержка с jitter: `2^n` полсекунды-секунды-две + случайная добавка, чтобы N воркеров, упёршихся в rate limit, не ретраились синхронно.
- `429` и `5xx` — ретраим; `400` (кривой запрос) — сразу вверх: сколько ни повторяй, тем же и упадёт.
- Всё, что знает про провайдера (base_url, ключ, таймаут) — в этом файле. Смена LM Studio → OpenRouter = одна строка в `.env`.

## 2. Фоновая обработка: POST /jobs → RabbitMQ → Celery

Синхронный эндпоинт держит соединение минуты — для пакета из 100 документов это смерть. Переносим пайплайн в фон: API принимает задачу, кладёт в очередь, возвращает `job_id`. Воркер забирает и выполняет.

### 2.1 Таблица jobs — источник правды о статусе

```sql
-- schema.sql
CREATE TABLE IF NOT EXISTS jobs (
    id          TEXT PRIMARY KEY,
    idempotency_key TEXT UNIQUE,
    status      TEXT NOT NULL DEFAULT 'pending',
    payload     JSONB NOT NULL,
    result      JSONB,
    attempts    INTEGER NOT NULL DEFAULT 0,
    error       TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

Статусная машина: `pending → extracting → generating → critiquing → approved | rejected | failed` (плюс `regenerating` в шаге 3).

### 2.2 Celery на RabbitMQ

Создайте `app/workers/celery_app.py` — точку входа воркера:

1. Создайте `Celery("card", ...)` с брокером из `settings.rabbitmq_url` и **`backend=None`**.
2. Настройте конфиг: `task_acks_late=True` и `task_reject_on_worker_lost=True`.
3. В конце файла импортируйте `app.workers.tasks` — без этого импорта задачи не зарегистрируются и при запуске будут «unregistered task».

Готовый вариант — в `example/` (или сверьтесь с ним после своей попытки).

**Что здесь происходит:**

- `backend=None` — принципиальный момент. Result backend Celery хранит возвращаемые значения тасок; но наш статус — это бизнес-состояние (`approved` с готовой карточкой), оно живёт в `jobs`. Не дублируем.
- `acks_late` + `reject_on_worker_lost`: сообщение подтверждается после выполнения. Убили воркер mid-task — сообщение вернулось в очередь, его заберёт другой воркер. Идемпотентность таски обязательна: повторный прогон с тем же `job_id` просто перезапишет статусы.

### 2.3 Таска = тот же пайплайн

Создайте `app/workers/tasks.py` с первой задачей `generate_card(job_id, supplier_text, feedback=None)`. Порядок действий внутри:

1. Повесьте на функцию декоратор `@celery_app.task(name="app.workers.tasks.generate_card", max_retries=2)`.
2. Откройте соединение с БД и выставьте job'у статус `extracting`.
3. Вызовите `steps.extract(supplier_text)` — помните, таска синхронная, а пайплайн async: нужен мост `asyncio.run(...)`.
4. Переведите статус в `generating` (с инкрементом попыток) и вызовите `steps.generate(facts, feedback)` — тем же мостом.
5. Выставьте статус `critiquing` и отправьте сообщение в очередь `card.critique` через `celery_app.send_task(...)`: в `kwargs` передайте `job_id`, `supplier_text` и сериализованные в JSON `facts` и `draft`.
6. Любое исключение ловите общим `except`: выставляйте статус `failed` с текстом ошибки и перебрасывайте исключение выше (`raise`) — пусть Celery применит свой `max_retries`.

**Callout — async SDK в sync-таске.** Celery-таски синхронны, а `Runner.run` — async. Мост — `asyncio.run(...)` на каждый вызов (не заворачивайте всю таску в один `asyncio.run` с долгим циклом — стратегия `max_retries` Celery работает на уровне sync-исключений). Это цена связки «лёгкий async-SDK + sync-воркер»;

### 2.4 Роутер: принять в очередь, отдать статус

Добавьте в `app/routers/jobs.py` два эндпоинта:

- **`POST /jobs`** — принимает `JobIn` (текст поставщика) и опциональный заголовок `Idempotency-Key`:
  1. Создайте job в БД через `jobs_repo.create_job(conn, {...}, idempotency_key)` — он вернёт `job_id` (для повторного ключа — существующий).
  2. Отправьте задачу в очередь `card.generate` через `celery_app.send_task(...)`, передав `job_id` и текст.
  3. Верните `202` с `{"id": job_id, "status": "pending"}`.
- **`GET /jobs/{job_id}`** — возвращает запись из `jobs`: статус, число попыток, результат (карточку), ошибку. Если job не найден — `404`.

Не забудьте подключить роутер в `app/main.py`.

`202 Accepted` (а не 201): запрос принят к обработке, но результат ещё не готов. Идемпотентность: повторный POST с тем же `Idempotency-Key` не создаёт дубль — `create_job` вернёт существующий `job_id` (клиент потерял ответ, ретрайнет — не будет двух карточек).

### Проверка

```bash
make worker   # отдельный терминал
curl -s -X POST localhost:8000/jobs -H 'Content-Type: application/json' \
  -d '{"supplier_text": "... тот же текст ..."}'
# → {"id":"a1b2c3...","status":"pending"}

curl -s localhost:8000/jobs/a1b2c3...   # через пару минут: approved + карточка
```

Очереди глазами: http://localhost:15672 (card/card) → Queues.

**Демо «вот зачем durability»:** запустите job, дождитесь статуса `generating`, убейте воркер (`Ctrl+C`). Сообщение вернулось в очередь (проверьте UI), но статус в `jobs` завис в `generating` навсегда — воркер умер между UPDATE'ами, никто его не поднимет. Restart воркера переисполнит таску с нуля (extract заново — деньги за LLM ещё раз). На шаге 4 Temporal решит ровно эту проблему.

---

## 3. Мульти-агент через брокер: critic + петля регенерации

Сейчас обе таски могли бы жить в одной очереди. Разносим агентов по очередям: `card.generate` и `card.critique`. Генератор и критик становятся независимыми сервисами — их можно масштабировать, обновлять и ронять по отдельности.

Добавьте в `app/workers/tasks.py` вторую задачу `critique_card(job_id, supplier_text, facts_json, draft_json)`. Что нужно сделать:

1. Декоратор — тот же паттерн: `@celery_app.task(name="app.workers.tasks.critique_card", max_retries=2)`.
2. Разберите вход: `facts_json` и `draft_json` — это строки, пришедшие в сообщении; провалидируйте их обратно в `SupplierFacts` и `CardDraft` через `model_validate_json`.
3. Вызовите `steps.critique(facts, draft)` (мост `asyncio.run`, как в 2.3) — получите `CritiqueReport`.
4. Развилка по вердикту:
   - `approve` — финализируйте: статус `approved` с карточкой в `result`, выход.
   - `regenerate` и попытки ещё есть (`jobs.attempts < MAX_ATTEMPTS`, константа 3 в модуле): статус `regenerating` и отправьте сообщение обратно в очередь `card.generate` — в `kwargs` положите `job_id`, `supplier_text` и `feedback` со списком issues критика.
   - попытки исчерпаны: статус `rejected` с карточкой и ошибкой «critic not satisfied».
5. Обёртка `try/except` — как в 2.3: `failed` + `raise`.

**Что здесь происходит:**

- **Агенты общаются сообщениями, а не вызовами.** Critic не вызывает генератор — он публикует сообщение в очередь `card.generate` с feedback в payload. Генератор не знает, кто его позвал.
- **Стейт — только в БД.** `facts_json`/`draft_json` путешествуют в сообщении; количество попыток — в `jobs.attempts`. Если обе таски упадут, ничего ценного не потеряно в памяти воркера.
- **Bounded loop.** `attempts < MAX_ATTEMPTS` (3) — страховка от бесконечного generate ↔ critique-цикла. LLM-критик может быть вечно недовольным; бюджет обязан быть конечным.
- Паттерн — **последовательная топология с обратной связью на инфраструктурном уровне**: роль «роутера» играет не модель, а брокер.

### Проверка

Подайте «плохой» текст — обрывок без характеристик: `{"supplier_text": "Товар. Хороший."}`. В логах воркера видно цикл: `step_generate_start → step_critique_start → job_regenerate → step_generate_start (feedback=True) → ...` — и финал `approved` или `rejected` после 3 попыток.

В UI RabbitMQ — две очереди с сообщениями; можно в реальном времени смотреть, как сообщение прыгает между ними.

---

## 4. Тот же пайплайн как Temporal workflow + human-in-the-loop

Проблема шага 2: упавший воркер = зависший статус и повтор с нуля. Проблема шага 3: «подожди решения модератора трое суток» не выражается в Celery вообще (таска не может спать днями). Обе решает durable execution.

### 4.1 Поднять сервер и воркер

```bash
make temporal          # temporal server (:7233) + UI (:8233) из docker compose
make temporal-worker   # отдельный терминал
```

Сервер и UI — контейнеры из compose-профиля `temporal` (образ `temporalio/auto-setup` сам создаёт схему в том же postgres; DB в контейнере — как в production, только локально). Для быстрой локальной разработки существует и `temporal server start-dev` — single binary с SQLite, ноль настройки; код воркера от способа запуска не меняется.

### 4.2 Workflow и activities

Три файла. Начните с activities — `app/temporal/activities.py`:

1. Оберните стадии из `app/services/steps.py` в activities: `extract_activity`, `generate_activity`, `critique_activity`, каждая с декоратором `@activity.defn`.
2. Данные между workflow и activities передавайте JSON-строками: activity принимает `facts_json`/`draft_json`, внутри делает `model_validate_json`, вызывает стадию и возвращает `model_dump_json()`. Валидация — на границе, история workflow хранит строки.

Дальше workflow — `app/temporal/workflows.py`, класс `CardWorkflow`:

1. В начале модуля оберните импорты `CritiqueReport` и activities в `with workflow.unsafe.imports_passed_through():` (зачем — в подводном камне ниже).
2. Определите таймаут activity константой модуля (например, `ACTIVITY_TIMEOUT = timedelta(seconds=300)`) — не из `settings`.
3. Класс `CardWorkflow` с `@workflow.defn`; в `__init__` — два поля: `_status` (строка) и `_human_decision` (опциональная строка).
4. Метод `run(supplier_text, max_attempts=3)` под `@workflow.run`: execute extract-activity → цикл «до max_attempts»: generate-activity (передайте факты и feedback, если он есть) → critique-activity → распарсите `CritiqueReport` → при `approve` выход из цикла, иначе `feedback = report.issues`.
5. После цикла — модерация: выставьте статус `awaiting human decision` и замрите на `workflow.wait_condition(...)`, пока `_human_decision` не заполнится сигналом. Завершите с `completed` или `rejected by human` и верните `draft_json`.
6. Сигнал `approve` под `@workflow.signal` — записывает решение в `_human_decision`. Query `current_status` под `@workflow.query` — возвращает `_status`.

И точка входа — `app/temporal_worker.py`: подключитесь `Client.connect(settings.temporal_host)`, запустите `Worker` с task queue из конфига, workflows=[CardWorkflow] и списком всех трёх activities.

Готовый вариант — в `example/`.

**Что здесь происходит:**

- **Workflow = рецепт, activities = шаги с side-effects.** `run()` описывает ЧТО и в каком порядке; каждый activity (LLM-вызов) выполняется отдельно, результат пишется в историю workflow. Упал воркер после generate? Сервер знает, что generate уже завершён, — при восстановлении реплеит историю и продолжит с critique, не повторяя дорогой вызов.
- **`wait_condition` + signal = human-in-the-loop.** Workflow стоит на паузе неопределённо долго: час, сутки, неделю. Не занимает процессор, не держит соединение. Оператор нажимает кнопку → POST-роутер шлёт сигнал → workflow просыпается и продолжает. В Celery это выразить нельзя.
- **Query** (`current_status`) — read-only просмотр состояния из UI без побочных эффектов.
- **Детерминизм.** Код `run()` исполняется многократно (реплеи) — в нём запрещены `datetime.now()`, `random`, HTTP, чтение конфига. Всё недетерминированное — в activities; таймауты — константы модуля.

**Подводный камень, на котором мы погорели при подготовке этого занятия (и вы, вероятно, тоже):** песочница workflow. Импорт внутри `run()` или на уровне модуля вне `imports_passed_through()` тянет pydantic → openai → httpx2 → `urllib.request` — песочница это режет с `RestrictedWorkflowAccessError`, workflow task падает, а в истории видно только `WorkflowTaskFailed`. Правила: (1) activities импортируются под `imports_passed_through()` на уровне модуля workflow; (2) в workflow-коде — только логика и лёгкие схемы; (3) когда видите `WorkflowTaskFailed` — первым делом `temporal workflow show` + лог воркера, там полный стектрейс импорта.

**Второй подводный камень — `args=` vs позиционный аргумент.** `execute_activity(fn, (a, b))` передаёт кортеж как ОДИН аргумент: activity получит `facts_json = (a, b)` и упадёт на `model_validate_json` с `JSON input should be string... input_type=list`. Хуже: activity упадёт идентично на каждом ретрее — retry-политика бессильна против детерминированно битых данных (это к вопросу о том, какие ошибки стоит ретраить). Правильно: `execute_activity(fn, args=[a, b])`.

### 4.3 FastAPI-обёртка

Создайте `app/routers/workflows.py` — управление workflow по HTTP:

- **`POST /workflows`** — старт: подключитесь к Temporal (`Client.connect`), сгенерируйте `wf_id` вида `card-<hex12>`, вызовите `client.start_workflow("CardWorkflow", args=[текст, 3], id=..., task_queue=...)` и верните `202` с `{"id", "status": "started"}`.
- **`GET /workflows/{wf_id}`** — статус: `handle.describe()` для run-статуса + `handle.query("current_status")` для нашего внутреннего.
- **`POST /workflows/{wf_id}/approve`** и **`/request-changes`** — сигналы: `handle.signal("approve")` / `handle.signal("request_changes")`.
- **`GET /workflows/{wf_id}/result`** — `handle.result()`, пока не завершён — `409`.

Подключите роутер в `app/main.py`.

### Проверка

```bash
curl -s -X POST localhost:8000/workflows -H 'Content-Type: application/json' \
  -d '{"supplier_text": "... тот же текст ..."}'
# → {"id":"card-abc123...","status":"started"}

curl -s localhost:8000/workflows/card-abc123...
# {"status":"awaiting human decision", ...}   ← ждали может быть минуты

curl -s -X POST localhost:8000/workflows/card-abc123.../approve
curl -s localhost:8000/workflows/card-abc123.../result
```

Откройте UI http://localhost:8233 → workflow `card-...`: история показывает каждый activity, его длительность, retry-попытки, input/output. Это observability, которую в Celery пришлось бы строить самим.

**Демо durability:** убейте temporal-воркер в момент `generating (attempt 1)`, подождите, запустите снова — workflow продолжится с прерванного места, extract не повторится. История в UI покажет, что шаг был выполнен «до» падения.

## 5 (опционально). Наблюдаемость и отладка

Инструменты, которыми смотрим на систему, когда что-то не работает:

```bash
make temporal-show ID=card-abc123...                  # история всех шагов workflow
celery -A app.workers.celery_app inspect active       # что делает celery прямо сейчас
```

Temporal CLI (`workflow show / list`, `task-queue describe`) живёт в контейнере
`temporal-admin-tools` — произвольная команда запускается так:

```bash
docker compose exec temporal-admin-tools temporal workflow list
```

- `job_id` / `workflow_id` в structlog-полях всех процессов — трейс проходит через границу очереди (id едет в payload сообщения).
- В UI RabbitMQ: вкладка Queues → сообщения, consumers, rates.
- В UI Temporal: история workflow — input/output каждого activity.

Для вебинара достаточно показать `temporal workflow show` на живом примере — обычно это момент «ааа, вот что происходило».
