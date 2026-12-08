# AI Search Reranker (Cloud Function)

Учебный пример: Cloud Function, которая принимает запрос, **сама** находит AI Search индексы по labels, параллельно опрашивает их через Responses API (`file_search` tool) и реранжирует собранные чанки через YandexGPT (LLM-as-judge).

**Function ID (live):** `<reranker-function-id>`
**URL:** `https://functions.yandexcloud.net/<reranker-function-id>`

## Пайплайн

```text
[Workflow httpCall POST]
       │
       ▼
handle(event)                            # index.py
  ├── config.load()                      # env → Config
  ├── discovery.discover_indexes()       # sdk.search_indexes.list() + filter labels
  ├── retrieval.retrieve_from_indexes()  # ThreadPoolExecutor → Responses API
  │                                      #   tool type="file_search" + vector_store_ids
  ├── judge.rerank()                     # Responses API + SYSTEM_JUDGE промпт
  └── return JSON {results, candidates, discovered_indexes, judge_used}
```

## Почему так

- **Discovery по labels вместо статичного списка ID**: добавили индекс с меткой `reranker=true` — CF сама его подхватила, без правок кода/env/редеплоя.
- **Responses API с `file_search` tool, не `search_index`**: tool `search_index` отдаёт **ответ модели** (YandexGPT генерирует текст по найденным чанкам), а для реранжирования нужны **raw chunks**. `file_search` с `vector_store_ids` возвращает `output[*].type="file_search_call"` с массивом `results[]` — там `text`, `score`, `filename`, `file_id`. В SDK `SearchIndexService` нет RPC `Search`, только CRUD — поэтому только через Responses API.
- **Один `vector_store_id` за запрос**: Yandex на >1 ID в `vector_store_ids` отвечает `400 FileSearch support only one vector store id`. Поэтому перебираем индексы параллельно, по одному call на индекс.
- **ThreadPoolExecutor вместо asyncio**: CF Python runtime синхронный, urllib блокирующий, потоки дают реальное распараллеливание без новых зависимостей.
- **LLM-as-judge вместо RRF/embeddings**: лучше ловит семантику, ценой 1 дополнительного LLM-вызова на запрос.

## Структура

```text
src/reranker/
├── index.py           # handle() — точка входа
├── discovery.py       # список индексов по labels (sdk.search_indexes.list)
├── retrieval.py       # параллельный retrieval через Responses API (file_search)
├── judge.py           # LLM-as-judge + parse_ranking с fallback + retry
├── prompt.py          # SYSTEM_JUDGE + build_user_prompt
├── config.py          # чтение env
└── requirements.txt   # yandex-ai-studio-sdk>=0.22.0
```

## Env vars

| Var | Default | Назначение |
|---|---|---|
| `YC_FOLDER_ID` | — (обязательный) | folder для IAM и model URI |
| `SEARCH_INDEX_LABEL_KEY` | `reranker` | ключ label для discovery |
| `SEARCH_INDEX_LABEL_VALUE` | `true` | значение label |
| `DISCOVERY_REFRESH_SEC` | `300` | TTL кэша discovery (warm invocations) |
| `TOP_K_PER_INDEX` | `3` | сколько чанков retrieve из каждого индекса |
| `TOP_K_FINAL` | `5` | сколько вернуть после реранкинга |
| `LLM_MODEL_URI` | `gpt://{FOLDER}/yandexgpt` | модель-судья |
| `JUDGE_MAX_RETRIES` | `2` | retry при malformed JSON |
| `DEBUG_DISCOVERY_ONLY` | `false` | вернуть только список найденных ID (без LLM) |

## Подготовка SA

SA функции нужен доступ к AI Studio и к своему folder. Роль `ai-search.user` **НЕ существует** в каталоге YC — для search indexes работает `ai.assistants.editor` (входит в composite-роль `ai.editor`).

```bash
FOLDER=<folder-id>
SA=<service-account-id>   # ai-studio-sa

# Listing/search indexes + file_search tool (discovery + retrieval)
yc resource-manager folder add-access-binding \
  --id=$FOLDER --role=ai.assistants.editor --service-account-id=$SA

# Вызов Foundation Models (YandexGPT для judge)
yc resource-manager folder add-access-binding \
  --id=$FOLDER --role=ai.languageModels.user --service-account-id=$SA
```

В текущем проекте SA `ai-studio-sa` уже имеет обе роли — повторно добавлять не нужно.

## Метки на индексы

CLI `yandex-ai-studio` не умеет ни `--labels` при создании, ни обновление меток. Единственный путь — SDK-метод `SearchIndex.update(labels=...)`:

```python
# tools/label_indexes.py — выполнить локально
from yandex_ai_studio_sdk import AIStudio

sdk = AIStudio(folder_id="<folder-id>")
for idx in sdk.search_indexes.list():
    new = idx.update(labels={"reranker": "true"})
    print(f"OK id={new.id} name={new.name!r} labels={new.labels}")
```

Для создания новых индексов с меткой — `sdk.search_indexes.create_deferred(files=..., labels={"reranker": "true"})`.

## Деплой

YC CF требует `requirements.txt` **в корне `--source-path`**. Так как в `src/` уже лежит `requirements-bot.txt` для другого CF, деплоим из отдельной staged-директории `.deploy/reranker_pkg/`:

```text
.deploy/reranker_pkg/
├── requirements.txt       # = src/reranker/requirements.txt
└── reranker/
    ├── __init__.py
    ├── config.py
    ├── discovery.py
    ├── index.py
    ├── judge.py
    ├── prompt.py
    └── retrieval.py
```

Сборка staged-папки и деплой:

```bash
# 1. staged-папка (один раз, или после правок кода)
mkdir -p .deploy/reranker_pkg/reranker
cp src/reranker/{__init__,config,discovery,index,judge,prompt,retrieval}.py \
   .deploy/reranker_pkg/reranker/
cp src/reranker/requirements.txt .deploy/reranker_pkg/

# 2. создание функции (один раз)
yc serverless function create reranker \
  --description "AI Search reranker (LLM-as-judge)"

# 3. релиз версии
yc serverless function version create \
  --function-name reranker \
  --runtime python312 \
  --entrypoint reranker.index.handle \
  --source-path .deploy/reranker_pkg \
  --memory 256MB \
  --execution-timeout 60s \
  --service-account-id <service-account-id> \
  --environment \
    YC_FOLDER_ID=<folder-id>,\
SEARCH_INDEX_LABEL_KEY=reranker,\
SEARCH_INDEX_LABEL_VALUE=true,\
TOP_K_PER_INDEX=3,TOP_K_FINAL=5

# 4. публичный доступ (нужно для httpCall из workflow и внешних тестов)
yc serverless function allow-unauthenticated-invoke --name reranker
```

`--source-path src` с `--entrypoint reranker.index.handle` тоже работает, но тогда нужен `src/requirements.txt` (вместо `requirements-bot.txt`), а это сломает деплой `telegram-bot`/`telegram-poller`. Staged-папка — чище.

## Локальный тест

```bash
# Только discovery (без траты токенов LLM) — проверить, что метки находятся
DEBUG_DISCOVERY_ONLY=true yc serverless function invoke reranker \
  --data '{"query":"тест"}'

# Полный пайплайн
yc serverless function invoke reranker \
  --data '{"query":"как оплатить подписку","top_k":5}'
```

Ожидаемый ответ (реальный прогон):

```json
{
  "results": [
    {"text": "...", "source_index": "fvtt...", "filename": "podpiska.md",
     "score": 0.87, "file_id": "fvt..."},
    ...
  ],
  "candidates": 9,
  "discovered_indexes": 3,
  "judge_used": true,
  "elapsed_ms": 5658
}
```

Поля `score` / `filename` / `file_id` приходят из `file_search.results[]` (retrieval). Judge меняет только порядок, не    score.

## Интеграция с Help Desk

В проекте есть отдельный **KB-дайджест workflow** (`src/kb_digest_workflow.yaml`), который использует reranker для ежедневной рассылки оператору. Конвейер:

```text
YDB (open tickets за 24ч)
   ↓
httpCall → CF reranker (топ-5 KB статей релевантных тикетам)
   ↓
aiStudioAgent (строит текстовый дайджест: тикеты + KB)
   ↓
httpCall → Telegram sendMessage (GET, обход блокировки POST)
```

### Шаги подключения

1. **Деплой CF reranker** — см. секцию «Деплой» выше. FUNCTION_ID: `<reranker-function-id>`.

2. **AI Search индексы** должны иметь метку `reranker=true` — см. «Метки на индексы».

3. **FUNCTION_ID уже подставлен** в `src/kb_digest_workflow.yaml`:

   ```yaml
   retrieve_kb:
     httpCall:
       url: 'https://functions.yandexcloud.net/<reranker-function-id>'
   ```

4. **Деплой workflow**:

   ```bash
   yc serverless workflow create --name kb-digest-daily \
     --spec src/kb_digest_workflow.yaml
   # или update если уже существует:
   yc serverless workflow execution start --name kb-digest-daily
   ```

5. **Право на запуск**. Timer запускает workflow от имени своего SA — нужны **две** роли на этот workflow:
   - `serverless.workflows.executor` — без неё: `400 ... can't invoke workflow <id>`
   - `serverless.workflows.viewer` — без неё (при наличии executor): `400 ... doesn't have get permission for workflow <id>` (API делает GET перед запуском)

   Обе с `grpcCode: 3`. Роль через точку; вариант с подчёркиваниями `serverless-workflows.workflow.executor` НЕ существует.

   ```bash
   yc serverless workflow add-access-binding \
     --name kb-digest-daily \
     --role serverless.workflows.executor \
     --service-account-id <service-account-id>
   yc serverless workflow add-access-binding \
     --name kb-digest-daily \
     --role serverless.workflows.viewer \
     --service-account-id <service-account-id>
   yc serverless workflow list-access-bindings --name kb-digest-daily
   ```

6. **Timer (каждый день в 10:00 MSK)**:

   ```bash
   yc serverless trigger create timer \
     --cron "0 7 ? * *" \
     --workflow-name kb-digest-daily
   # 07:00 UTC = 10:00 MSK, cron в UTC
   ```

7. **Тест вручную** (без ожидания таймера):

   ```bash
   yc serverless workflow execution start --name kb-digest-daily \
     --input '{}'
   ```

### Изоляция от Help Desk

Workflow **не меняет** существующий `src/workflow.yaml` (daily-escalation) и `src/telegram_poller.py`. Это отдельный pipeline, который запускается по своему таймеру и пишет в тот же Telegram-чат оператора.

## Риски и отладка

| Симптом | Причина | Что делать |
|---|---|---|
| `error: no indexes found` | ни один индекс не имеет метки | запустить `tools/label_indexes.py` (см. выше) |
| `DISCOVERY_ERROR ... 403` | SA без `ai.assistants.editor` | `add-access-binding` (см. выше) |
| `judge_used: false`, `JUDGE_PARSE_FAIL` в логах | модель вернула malformed JSON | парсер уже умеет markdown fence + quoted strings; если всё равно падает — поднять `JUDGE_MAX_RETRIES`, посмотреть `JUDGE_PARSE_FAIL raw=...` |
| `400 FileSearch support only one vector store id` | в `vector_store_ids` передали >1 ID | в коде этого нет, но если reimplement — держать строго один ID на вызов |
| `results` повторяет порядок `candidates` | судья ничего не поменял (возможно, реально наиболее релевантный уже первый) | проверить `candidates` на разнообразие |
| `RETRIEVAL_OK chunks=0` для всех индексов | `file_search` не нашёл совпадений | проверить, что в индексе есть контент по теме запроса |
| все `score=0.0` | модель не нашла релевантных чанков (но file_search всё равно что-то вернул) | нормальная ситуация для vague-запросов; judge отработает по тексту |
