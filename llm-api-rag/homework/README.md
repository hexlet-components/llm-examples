# Домашнее задание. OpenAI Agents SDK

Задание на основе `../template/` и `../practice.md`. Четыре обязательных шага + один
опциональный. Каждый шаг — отдельный файл, шаги собираются друг на друге.

## Структура

| Файл | Шаг | Что тренируем |
|---|---|---|
| `common.py` | — | config LM Studio, схема `CardDraft`, tool `is_known_brand` |
| `hw1_basic.py` | 1 | простейший агент: текст → текст |
| `hw2_structured.py` | 2 | structured output через Pydantic |
| `hw3_tools.py` | 3 | function tool + инспекция `result.new_items` |
| `hw4_streaming.py` | 4 | `run_streamed`, поток токенов |
| `hw5_external.py` | 5 (опц.) | внешний API через `.env` и `pydantic-settings` |

## Подготовка

1. Python 3.12, LM Studio запущен на `:1234`, модель загружена:

```bash
curl http://localhost:1234/v1/models   # скопируй id модели
```

2. Окружение:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. Впиши `MODEL_ID` в `common.py`.

## Задание

Все TODO помечены в коде, подсказки — в docstring и ссылках на `../practice.md`.

### Часть 1. Каркас (`common.py`)

- [ ] Реализуй `setup_llm_client()`: `set_default_openai_client(...)` +
      `set_default_openai_api("chat_completions")` + `set_tracing_disabled(True)`.
      Без последнего SDK упадёт с 401 на не-OpenAI ключе.
- [ ] Опиши поля `CardDraft`: `title` (str, до 60 символов), `description` (str),
      `characteristics` (dict[str, str]), `benefits` (list[str], default `[]`).
- [ ] Реализуй `is_known_brand` под декоратором `@function_tool`: docstring с
      описанием аргументов (SDK берёт из него схему), тело — `name.lower() in BRAND_DB`.

### Часть 2. Агент текст → текст (`hw1_basic.py`)

- [ ] Собери `Agent` с instructions «marketplace copywriter» (см. `../practice.md` §3)
      и моделью из `common.MODEL_ID`.
- [ ] Запусти через `Runner.run(agent, SUPPLIER_TEXT)`, напечатай `final_output`.

### Часть 3. Structured output (`hw2_structured.py`)

- [ ] Подключи `output_type=AgentOutputSchema(CardDraft, strict_json_schema=False)`.
      `strict_json_schema=False` обязателен: strict-режим OpenAI запрещает
      `additionalProperties`, поле `characteristics: dict[str, str]` под него не проходит.
- [ ] Запусти и напечатай `draft.model_dump_json(indent=2)`.
- [ ] Проверь руками: `characteristics` заполнены реальными парами из описания,
      `title` не длиннее 60 символов.

### Часть 4. Tool (`hw3_tools.py`)

- [ ] Передай `tools=[is_known_brand]` и дополни instructions: перед генерацией
      проверить бренд, если найден — добавить пометку «Официальный бренд».
- [ ] После запуска распечатай `result.new_items`, отфильтровав `tool_call_item`.
- [ ] Эксперимент: замени в `SUPPLIER_TEXT`
      «МиксерПро» на бренд из `BRAND_DB` (например, «philips») и перезапусти.
      Зафиксируй: вызвала ли модель `is_known_brand` до генерации карточки и
      появилась ли пометка.

### Часть 5 (опционально). Внешний API через .env (`hw5_external.py`)

- [ ] Создай `.env` по образцу `.env.example` (в `.gitignore` он уже есть) с ключом
      любого OpenAI-compatible provider (Z.ai GLM, OpenRouter, ...).
- [ ] Реализуй `env_config.py` на `pydantic-settings` (`env_prefix="LLM_"`).
- [ ] Собери модель явным instance `OpenAIChatCompletionsModel(model=..., openai_client=...)`.
