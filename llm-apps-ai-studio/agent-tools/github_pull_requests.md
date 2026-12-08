# Tool: `github_pull_requests`

Yandex Cloud Function — список и детали pull request'ов GitHub-репозитория.

## Когда использовать

- Нужно посмотреть, какие PR сейчас открыты (для ежедневного ревью или отчёта).
- Нужно достать конкретный PR по номеру — его заголовок, body, base/head, ссылки на diff.
- Хочешь компактный список для LLM, без траты токенов на полный payload.

## Когда НЕ использовать

- Нужна инфа о репо (звёзды, описание, default branch) — используй `github_repo_info`.
- Нужна структура папок — используй `github_tree`.
- Нужен diff PR (список изменённых файлов и патчи) — этот tool пока не отдаёт; добавить можно через `/repos/{owner}/{repo}/pulls/{N}/files`.

## Параметры (input)

| Формат `q` | Что вернёт |
|---|---|
| `owner/repo/pulls` | Краткий список открытых PR (до 30 шт.) |
| `owner/repo/pulls/42` | Полный объект PR #42 |

### JSON Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "q": {
      "type": "string",
      "pattern": "^[\\w.\\-]+/[\\w.\\-]+/pulls(/\\d+)?$",
      "description": "owner/repo/pulls или owner/repo/pulls/N"
    }
  },
  "required": ["q"],
  "additionalProperties": false
}
```

## Примеры вызова

```text
?q=koeshiro/ssg-example/pulls
?q=anthropics/anthropic-sdk-python/pulls/42
```

## Структура ответа

### `owner/repo/pulls` — краткий список

```json
[
  {
    "number": 42,
    "title": "Fix auth header parsing",
    "user": "koeshiro",
    "updated_at": "2026-07-08T14:23:00Z",
    "draft": false,
    "html_url": "https://github.com/koeshiro/ssg-example/pull/42"
  }
]
```

Список фильтрованный — отдаёт только поля, нужные для принятия решений LLM. Если нужен полный payload, переходи на `pulls/N`.

### `owner/repo/pulls/42` — конкретный PR

Полный объект PR: body, head/base SHA и repo, commits count, comments count, `diff_url`, `patch_url`, merged status и т.д. (поля из `GET /repos/{owner}/{repo}/pulls/{N}`).

## Коды ответа

- `200` — успех.
- `400` — некорректный `q`.
- `404` — репо или PR не найдены.
- `401/403` — токен.
- `500` — внутренняя ошибка.

## Деплой

```bash
yc serverless function create --name github-pull-requests

yc serverless function version create \
  --function-name github-pull-requests \
  --runtime python312 \
  --entrypoint github_pull_requests.handler \
  --memory 128m \
  --execution-timeout 10s \
  --source-path ./github_pull_requests.py \
  --environment GITHUB_TOKEN=ghp_xxx

yc serverless function trigger create http \
  --name github-pull-requests-http \
  --function-name github-pull-requests
```

## Как LLM с этим работать

1. **Сначала `pulls` (без номера)** — получить обзор активных PR.
2. **Для приоритетного PR — `pulls/N`** — полный объект, чтобы понять контекст и принять решение (прокомментировать / создать тикет / попросить ревью).
3. Не запрашивай `pulls/N` для всех PR подряд — каждый вызов расходует GitHub rate-limit (5000/час для авторизованных запросов).
