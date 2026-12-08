# kb_search — agent tool spec

Спецификация YC Serverless Workflow `kb-search` (`src/kb_search_workflow.yaml`) в формате agent tool: имя, когда вызывать, input/output JSON-schema, примеры, ошибки. Используется как контракт при подключении workflow к агенту (MCP Hub CF / AI Studio Agent / внешний orchestrator).

## Tool

```yaml
name: kb_search
description: |
  Поиск top-1 релевантной статьи в базе знаний Help Desk по текстовому запросу.
  Возвращает один документ (или null, если ничего не найдено).
  Использовать, когда агенту нужно поднять KB-статью по вопросу пользователя
  или по содержанию тикета: «как оплатить», «не приходит код», «сбросить пароль» и т.п.
  НЕ использовать для: пакетного дайджеста по нескольким тикетам
  (для этого — kb_digest_daily), записи в YDB, отправки в Telegram.
```

## Input schema

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "query": {
      "type": "string",
      "minLength": 1,
      "description": "Текстовый запрос на естественном языке. Лемматизировать/чистить не нужно — judge работает по семантике."
    }
  },
  "required": ["query"]
}
```

`top_k` в input намеренно не экспонируется — workflow зафиксирован на top-1 (`top_k: 1` в `body`). Если нужен top-N, использовать CF reranker напрямую (`https://functions.yandexcloud.net/<reranker-function-id>`).

## Output schema

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "document": {
      "oneOf": [
        { "type": "null" },
        {
          "type": "object",
          "properties": {
            "text":          { "type": "string", "description": "Тело чанка из индекса" },
            "source_index":  { "type": "string", "description": "AI Search index ID" },
            "filename":      { "type": "string", "description": "Имя файла-источника (например, podpiska.md)" },
            "file_id":       { "type": "string", "description": "ID файла в AI Studio" },
            "score":         { "type": "number", "description": "0.0–1.0, из file_search retrieval; judge порядок, не score" }
          }
        }
      ],
      "description": "Top-1 документ после LLM-реранжирования. null — если reranker вернул пустой results[]."
    }
  },
  "required": ["document"]
}
```

## Контракт под капотом

```text
agent → yc serverless workflow execution start kb-search --json-input {"query"}
                │
                ▼
       retrieve_kb (httpCall POST)
                │   body:     {"query": .query, "top_k": 1}
                │   endpoint: CF reranker <reranker-function-id>
                │             (discovery по labels → file_search → LLM-as-judge)
                ▼
       output: {"document": (.results[0] // null)}
                │
                ▼
       finish_ok
```

Discovery/retrieval/judge выполняются внутри CF reranker — workflow видит только итоговый массив `results[]`. См. `src/reranker/README.md`.

## Примеры вызова

**CLI (ручной тест):**

```bash
yc serverless workflow execution start kb-search \
  --json-input '{"query":"как оплатить подписку"}'
```

**Ожидаемый output (есть результат):**

```json
{
  "document": {
    "text": "Для оплаты подписки откройте «Настройки → Биллинг»...",
    "source_index": "fvtt...",
    "filename": "podpiska.md",
    "file_id": "fvt...",
    "score": 0.87
  }
}
```

**Ожидаемый output (ничего не найдено):**

```json
{ "document": null }
```

**Из агента (MCP Hub CF dispatch):**

```json
{ "tool": "kb_search", "args": { "query": "не приходит sms-код" } }
```

## Поведение на границах

| Ситуация | Что вернёт workflow |
|---|---|
| `query` пустой/отсутствует | CF reranker → HTTP 400 `{"error":"missing query"}`; workflow упадёт с httpCall-ошибкой |
| Нет индексов с меткой `reranker=true` | CF reranker → HTTP 404; workflow упадёт |
| Индексы есть, но `file_search` ничего не нашёл | `{"document": null}` (шаг finish_ok, без ошибки) |
| Judge не смог распарсить ответ за все retry | pass-through порядка retrieval; `document` всё равно валиден |

Агент должен обрабатывать `document: null` как «ничего не нашёл» и не пытаться ретраить — это успешное завершение workflow с пустым результатом.

## Изоляция

Не зависит от YDB, AI Studio Agent и Telegram. Чистый httpCall → CF reranker → выход. Можно вызывать синхронно из агента без side-effects.

## Деплой workflow

```bash
yc serverless workflow create --name kb-search \
  --spec src/kb_search_workflow.yaml
# update:
yc serverless workflow update --name kb-search \
  --spec src/kb_search_workflow.yaml
```

**Право на запуск (обязательно).** SA, от имени которого происходит вызов (MCP Hub CF / timer / внешний агент), должен иметь **две** роли на этот workflow:

- `serverless.workflows.executor` — право запуска. Без неё: `400 ... can't invoke workflow <id>`.
- `serverless.workflows.viewer` — право читать метаданные. Без неё (при наличии executor): `400 ... doesn't have get permission for workflow <id>`. API делает GET перед запуском, поэтому viewer нужен даже для invoke.

Обе ошибки приходят с `grpcCode: 3` и выглядят как кривой payload — это ACL, не payload. Роли через точку; вариант с подчёркиваниями `serverless-workflows.workflow.executor` НЕ существует.

```bash
yc serverless workflow add-access-binding \
  --name kb-search \
  --role serverless.workflows.executor \
  --service-account-id <service-account-id>
yc serverless workflow add-access-binding \
  --name kb-search \
  --role serverless.workflows.viewer \
  --service-account-id <service-account-id>
yc serverless workflow list-access-bindings --name kb-search  # проверить обе
```

CF reranker должен быть задеплоен и публично вызываем (`allow-unauthenticated-invoke`) — см. `src/reranker/README.md`, Function ID `<reranker-function-id>` уже вписан в yaml.
