# ПримерыAgentTools

Yandex Cloud Functions для работы с GitHub API — учебные материалы модуля 1. Каждый tool делает **только одну вещь** — так агенту проще выбрать правильный, а код проще тестировать и поддерживать.

## Структура

| Tool | Что делает | Формат `q` |
|---|---|---|
| `github_repo_info` | Метаданные репозитория (звёзды, язык, default branch, лицензия) | `owner/repo` |
| `github_pull_requests` | Список PR и конкретный PR | `owner/repo/pulls[, /N]` |
| `github_tree` | Структура папок проекта | `owner/repo/tree[, /BRANCH]` |

Каждый tool идёт парой:

- `*.py` — реализация (Yandex Cloud Function).
- `*.md` — LLM-описание (когда использовать, JSON Schema, примеры, коды ответов).

## Общие принципы

- **Read-only** — ничего не пишут на GitHub.
- **Один query-параметр `q`** — формат зависит от tool'а.
- **Без внешних зависимостей** — только stdlib Python, деплоится одним `.py` файлом.
- **PAT через переменную окружения** `GITHUB_TOKEN` (для прода — Lockbox).
- **JSON in / JSON out** — удобно вызывать из агентов и Yandex Workflows.

## Быстрый старт

1. Сгенерируй GitHub PAT: <https://github.com/settings/tokens>
   - Для приватных репо: scope `repo`.
   - Для публичных: достаточно `public_repo` или даже без scope.
2. Задеплой каждый tool отдельно (команды в соответствующем `.md`).
3. Создай HTTP-триггер для каждого.
4. Дёргай по URL: `https://functions.yandexcloud.net/<id>?q=...`.

## Типичный workflow агента

```text
1. github_repo_info    — проверить что репо существует, понять default_branch
2. github_tree         — понять организацию кода
3. github_pull_requests— посмотреть активные PR
4. github_pull_requests/N — взять детали конкретного PR для анализа
```

## Дальнейшие расширения

- **Lockbox** для безопасного хранения токена.
- **`github_contents`** — чтение конкретных файлов (`/contents/{path}`).
- **`github_pr_diff`** — diff PR через `/pulls/{N}/files`.
- **`github_issues`** — список и создание issues.
- **Timer-триггер + Yandex Tracking** — ежедневный отчёт по новым PR.
