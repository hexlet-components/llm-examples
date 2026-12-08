# Workflow. Построение LLM-пайплайнов

| Каталог | Что внутри |
| --- | --- |
| [`workflow/`](workflow/) | Telegram-бот, описания workflow, reranker на Cloud Functions и функции заявок на YDB |
| [`../shared/hexlet-kb/`](../shared/hexlet-kb/) | база знаний, по которой ищет агент |

В YAML и README вместо идентификаторов облака стоят заглушки вида `<folder-id>`. Подставьте идентификаторы своего каталога, сервисного аккаунта и функций. Боту нужны переменные окружения `TELEGRAM_BOT_TOKEN`, `YC_FOLDER_ID`, `MCP_SERVER_URL` и `SEARCH_INDEX_IDS`.

Тесты reranker запускаются без облака.

```bash
cd workflow/reranker
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt pytest
cd .. && reranker/.venv/bin/python -m pytest reranker/tests
```
