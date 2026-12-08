# Демо OpenAI Agents SDK — готовый пример

Рабочий код к `../practice.md`. Тот же мини-агент («текст поставщика → черновик карточки товара»), разложенный по шагам, чтобы на вебинаре переключаться между файлами и показывать, как агент обрастает: structured output → tools → streaming.

## Что внутри

| Файл | Соответствует в практике | Что добавляется |
|---|---|---|
| `common.py` | §2 | Конфиг LM Studio, `CardDraft`, `is_known_brand` |
| `step1_basic.py` | §3 | `Agent` + `Runner.run` — текст → текст |
| `step2_structured.py` | §4 | `output_type=CardDraft` — Pydantic-схема |
| `step3_tools.py` | §5 | `tools=[is_known_brand]` + инспекция `new_items` |
| `step4_streaming.py` | §6 | `Runner.run_streamed` — поток токенов |
| `env_config.py` | §7 | `ExternalLLMSettings` — читает `.env` через pydantic-settings |
| `step5_external.py` | §7 | Внешний API (OpenRouter), модель инстансом `OpenAIChatCompletionsModel` |
| `.env.example` | §7 | Шаблон: `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL` |

## Запуск

1. **Python 3.12:** `python3.12 --version`.
2. **LM Studio:** скачать модель (рекомендация — `gemma-4-e4b-it`, GGUF Q4_K_M), вкладка **Developer → Start Server**, порт `:1234`.
3. **Проверить сервер:**
   ```bash
   curl http://localhost:1234/v1/models
   ```
   Скопировать `id` модели в `common.py` → `MODEL_ID`.
4. **Окружение:**
   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
5. **Любой шаг:**
   ```bash
   python step1_basic.py        # текст на stdout
   python step2_structured.py   # JSON-карточка
   python step3_tools.py        # JSON + лог tool calls
   python step4_streaming.py    # токены по мере генерации
   ```

## Шаг 5: внешний API через .env

`step5_external.py` ходит к Z.ai GLM (или любому OpenAI-compatible провайдеру) вместо локального LM Studio. Ключ и base_url — в `.env`:

```bash
cp .env.example .env
# впиши свой Z.ai API key: https://z.ai/
python step5_external.py
```

Модель передаётся в `Agent` инстансом `OpenAIChatCompletionsModel`, а не строкой — иначе SDK пытается разобрать префикс `google/` как имя провайдера и падает. Подробнее — в `../practice.md` §7.

## Мост в каркас проекта

Позже `structured_agent` отсюда переедет внутрь `app/services/card_service.py`, обернётся в `POST /draft-card` на FastAPI и получит retry / logging / tracing. То есть `step2_structured.py` — это ядро будущего сервиса.
