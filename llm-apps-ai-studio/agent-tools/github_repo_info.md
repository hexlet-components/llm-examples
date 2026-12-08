# Tool: `github_repo_info`

Yandex Cloud Function — возвращает метаданные GitHub-репозитория. Это первый и самый простой tool в наборе: один аргумент, один HTTP-вызов, один объект в ответе.

## Когда использовать

- Нужно узнать описание, звёзды, форки, язык, лицензию, default branch.
- Нужно проверить, существует ли репозиторий вообще.
- Нужно взять базовый URL/SHA для последующих вызовов (например, чтобы передать ветку в `github_tree`).

## Когда НЕ использовать

- Нужны PR — используй `github_pull_requests`.
- Нужна структура папок — используй `github_tree`.
- Нужен контент конкретного файла — этого tool не отдаёт.

## Параметры (input)

| Формат `q` | Что вернёт |
|---|---|
| `owner/repo` | Полный объект репозитория из GitHub REST API |

### JSON Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "q": {
      "type": "string",
      "pattern": "^[\\w.\\-]+/[\\w.\\-]+$",
      "description": "owner/repo"
    }
  },
  "required": ["q"],
  "additionalProperties": false
}
```

## Примеры вызова

```text
?q=koeshiro/ssg-example
?q=anthropics/anthropic-sdk-python
```

## Структура ответа

Возвращает полный объект `GET /repos/{owner}/{repo}`. Ключевые поля, которые обычно нужны LLM:

```json
{
  "full_name": "koeshiro/ssg-example",
  "description": "Static site generator example",
  "default_branch": "main",
  "language": "Python",
  "stargazers_count": 42,
  "forks_count": 7,
  "open_issues_count": 3,
  "license": {"spdx_id": "MIT"},
  "html_url": "https://github.com/koeshiro/ssg-example",
  "created_at": "2025-01-15T10:00:00Z",
  "updated_at": "2026-07-08T14:23:00Z"
}
```

## Коды ответа

- `200` — успех, JSON в теле.
- `400` — некорректный `q`.
- `404` — репозитория нет или нет прав на него.
- `401/403` — проблема с `GITHUB_TOKEN`.
- `500` — токен не задан или внутренняя ошибка.

## Деплой

```bash
yc serverless function create --name github-repo-info

yc serverless function version create \
  --function-name github-repo-info \
  --runtime python312 \
  --entrypoint github_repo_info.handler \
  --memory 128m \
  --execution-timeout 10s \
  --source-path ./github_repo_info.py \
  --environment GITHUB_TOKEN=ghp_xxx

yc serverless function trigger create http \
  --name github-repo-info-http \
  --function-name github-repo-info
```

## Заметки

- Read-only. Идемпотентный — можно безопасно кешировать и ретраить.
- `GITHUB_TOKEN` через `--environment` виден в `yc ... version list` — для прода использовать Lockbox.
