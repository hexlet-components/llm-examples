# Tool: `github_tree`

Yandex Cloud Function — возвращает структуру папок проекта через GitHub Git Trees API. Полезен, чтобы LLM (или человек) быстро понял организацию кода без скачивания репозитория.

## Когда использовать

- Нужно понять, какие каталоги и файлы в репозитории, до чтения конкретных файлов.
- LLM должен спланировать навигацию: «сначала src/, потом utils/, потом tests/».
- Хочешь проверить, есть ли определённый путь (например, `.github/workflows/`, `pyproject.toml`, `package.json`) без отдельного запроса на каждый файл.

## Когда НЕ использовать

- Нужно содержимое файла — используй `GET /repos/{owner}/{repo}/contents/{path}` (отдельный tool).
- Репо очень большое (>100k файлов или >7MB) — Git Trees API обрежет ответ, в поле `truncated` будет `true`. Часть файлов не попадёт в дерево. Для таких случаев нужен обход по шардам.
- Нужна только последняя инфа о репо (звёзды, описание) — проще через `github_repo_info`.

## Параметры (input)

| Формат `q` | Что вернёт |
|---|---|
| `owner/repo/tree` | Структура папок default branch (обычно `main`) |
| `owner/repo/tree/dev` | Структура папок ветки `dev` |

### JSON Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "q": {
      "type": "string",
      "pattern": "^[\\w.\\-]+/[\\w.\\-]+/tree(/[\\w.\\-/]+)?$",
      "description": "owner/repo/tree[, /BRANCH]"
    }
  },
  "required": ["q"],
  "additionalProperties": false
}
```

## Примеры вызова

```text
?q=koeshiro/ssg-example/tree
?q=koeshiro/ssg-example/tree/dev
?q=anthropics/anthropic-sdk-python/tree
```

## Структура ответа

```json
{
  "branch": "main",
  "truncated": false,
  "tree": {
    "src": {
      "index.py": null,
      "utils": {"helpers.py": null}
    },
    "tests": {"test_index.py": null},
    "README.md": null,
    "pyproject.toml": null,
    ".github": {"workflows": {"ci.yml": null}}
  }
}
```

- **Папка** → `{}` (dict, возможно пустой).
- **Файл** → `null`.
- `truncated: true` — дерево обрезано GitHub, часть путей не попала.

## Коды ответа

- `200` — успех.
- `400` — некорректный `q`.
- `404` — репо или ветка не найдены.
- `401/403` — токен.
- `500` — внутренняя ошибка.

## Деплой

```bash
yc serverless function create --name github-tree

yc serverless function version create \
  --function-name github-tree \
  --runtime python312 \
  --entrypoint github_tree.handler \
  --memory 128m \
  --execution-timeout 10s \
  --source-path ./github_tree.py \
  --environment GITHUB_TOKEN=ghp_xxx

yc serverless function trigger create http \
  --name github-tree-http \
  --function-name github-tree
```

## Как LLM с этим работать

1. **Сначала `tree`** — получить обзор организации кода.
2. Если нужны конкретные файлы — вызывай соответствующий tool (пока нет в наборе; можно добавить `github_contents`).
3. Для больших репозиториев — проверяй `truncated`. Если `true`, дальше нужно запрашивать поддеревья по SHA.
