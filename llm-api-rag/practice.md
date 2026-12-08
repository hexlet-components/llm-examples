# Практика. Демо на OpenAI Agents SDK

**Цель:** собрать одну и ту же мини-задачу — «по тексту описания поставщика сгенерировать черновик карточки товара» — на Python через OpenAI Agents SDK, и через неё почувствовать, что такое code-подход. В конце урока у студента в руках рабочий мини-агент, который можно сравнить с тем, как та же задача решалась в Dify / n8n / LangChain.

**Стек практики:** Python 3.14 · `openai-agents` · LM Studio как локальный OpenAI-compatible endpoint · Pydantic v2 для structured output.

**Что вынесем на демо:** (1) агент — это Python-класс, (2) модель подключается через `base_url`, (3) structured output — это Pydantic-схема, (4) tools — обычные функции с типами.

---

## 0. Что нужно заранее

- Python 3.14 (`uv python find 3.14`).
- [LM Studio](https://lmstudio.ai/) установлен и запущен.
- В LM Studio скачана любая chat-модель с поддержкой tool calling. Рекомендация на старт: `gemma-4-e4b-it` (GGUF, Q4_K_M) — маленькая, RU-говорящая, адекватно вызывает инструменты.
- [uv](https://docs.astral.sh/uv/) установлен. Проект и окружение создаёт `uv init`, пакеты ставит `uv add`.

---

## 1. Поднять LM Studio как локальный OpenAI API

LM Studio умеет поднимать OpenAI-compatible сервер на порту `1234`. Это и есть наш «LLM API» — замена OpenRouter / OpenAI без отрыва от ноутбука.

1. В LM Studio: слева вкладка **Developer** → **Start Server**.
2. В дропдауне выбрать загруженную модель (например, `gemma-4-e4b-it`).
3. Нажать **Start Server**. Внизу появится `http://localhost:1234/v1`.
4. Проверить, что сервер отвечает:

```bash
curl http://localhost:1234/v1/models
```

Ожидаемый ответ — JSON со списком загруженных моделей. Скопируй поле `id` модели — оно понадобится в коде ниже.

**Параметры для кода:**

| Переменная | Значение |
|---|---|
| `base_url` | `http://localhost:1234/v1` |
| `api_key` | любая строка, LM Studio её не проверяет; договоримся `"lm-studio"` |
| `model` | `id` модели из ответа `/v1/models` |

---

## 2. Установить SDK и зависимости

```bash
uv add openai-agents pydantic
```

`openai-agents` тянет `openai` SDK под капотом — им пользуется для HTTP-вызовов.

Создаём файл `demo.py` и пишем минимальный каркас:

```python
# demo.py
from openai import AsyncOpenAI
from agents import (
    Agent,
    Runner,
    set_default_openai_api,
    set_default_openai_client,
    set_tracing_disabled,
)

BASE_URL = "http://localhost:1234/v1"
API_KEY = "lm-studio"
MODEL_ID = "gemma-4-e4b-it"  # подставь id из /v1/models

# 1. Создаём OpenAI-клиент, который ходит в LM Studio
custom_client = AsyncOpenAI(base_url=BASE_URL, api_key=API_KEY)

# 2. Делаем его дефолтным для агентов
set_default_openai_client(custom_client)

# 3. Переключаемся на Chat Completions API. По умолчанию SDK использует Responses
#    API (`/v1/responses`) — его знает только OpenAI. LM Studio / Ollama / OpenRouter
#    говорят только на Chat Completions (`/v1/chat/completions`). Без этого модель
#    получает непонятный запрос и не возвращает JSON.
set_default_openai_api("chat_completions")

# 4. Отключаем трейсинг: иначе SDK попытается отправить спаны на api.openai.com
#    и упадёт с 401 при не-OpenAI ключе.
set_tracing_disabled(True)
```

Эти четыре вызова на старте — единственное отличие от «обычного» кода под OpenAI. Весь остальной код агентов работает как с любым OpenAI-compatible endpoint.

---

## 3. Шаг 1. Простейший агент: текст → текст

Начнём с минимума: подаём описание поставщика, получаем черновик текстом.

```python
# добавляем в demo.py
import asyncio

SUPPLIER_TEXT = """
Блендер погружной «МиксерПро 800». Мощность 800 Вт, питание от сети 220 В.
6 скоростей + турбо-режим. Металлическая ножка, съёмный венчик из нержавейки.
В комплекте: мерный стакан 700 мл. Длина кабеля 1.2 м. Цвет чёрный.
Гарантия 12 месяцев. Страна-производитель: Китай.
"""

agent = Agent(
    name="Card Drafter",
    instructions=(
        "Ты — копирайтер маркетплейса. Из описания поставщика сделай черновик "
        "карточки товара: короткий заголовок (до 60 символов) и описание на "
        "3-4 предложения, продающее, без воды. Только на русском."
    ),
    model=MODEL_ID,
)


async def main():
    result = await Runner.run(agent, SUPPLIER_TEXT)
    print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
```

Запуск:

```bash
python demo.py
```

**Что здесь происходит:**

- `Agent(...)` — описание роли и модели. Это и есть «агент» в SDK: имя + инструкции + модель (+ опционально tools, output_type, handoffs).
- `Runner.run(agent, prompt)` — асинхронный запуск; возвращает объект `RunResult` с полем `final_output`.
- Никаких цепочек, memory, графов — то, что в LangChain занимает 5 абстракций, здесь буквально один класс.

**Сравнение с Dify на демо:** в Dify та же задача — перетащить ноду LLM, вписать промпт, нажать Run. В коде — 5 строк на агента. На этом шаге оба подхода примерно равны; разница emerges на следующих шагах.

---

## 4. Шаг 2. Structured output через Pydantic

Свободный текст неудобно класть в БД или показывать в UI. Заставляем агента возвращать JSON по схеме.

```python
# добавляем в demo.py
from agents import AgentOutputSchema
from pydantic import BaseModel, Field


class CardDraft(BaseModel):
    title: str = Field(description="Заголовок карточки, до 60 символов")
    description: str = Field(description="Описание на 3-4 предложения")
    characteristics: dict[str, str] = Field(
        description="Словарь характеристик: ключ-значение"
    )
    benefits: list[str] = Field(default_factory=list, description="Список преимуществ")


structured_agent = Agent(
    name="Card Drafter Structured",
    instructions=(
        "Из описания поставщика сделай черновик карточки. "
        "Характеристики — как словарь ключ-значение. "
        "Преимущества — 3-5 буллетов."
    ),
    model=MODEL_ID,
    # strict_json_schema=False: характеристики — dict[str, str], а strict-режим
    # OpenAI запрещает additionalProperties. Локальным моделям строгий режим не нужен.
    output_type=AgentOutputSchema(CardDraft, strict_json_schema=False),
)


async def main():
    result = await Runner.run(structured_agent, SUPPLIER_TEXT)
    draft: CardDraft = result.final_output
    print(draft.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())
```

**Что важно проговорить со студентами:**

- SDK под капотом генерирует JSON Schema из Pydantic-модели и передаёт её в `response_format`. Никакого ручного JSON-парсинга.
- `result.final_output` уже типизирован как `CardDraft` — это валидированный Pydantic-объект.
- Если модель вернёт невалидный JSON — SDK сам бросит `ModelBehaviorError` (или дёрнет `output_validator`, если задан).
- LM Studio с моделями gemma / Llama 3.x справляется с JSON-mode адекватно; старые модели (Llama 2, Mistral 7B без instruction-tuning) — часто нет.
- **Strict JSON schema и `dict[str, str]`:** по умолчанию SDK включает strict-режим OpenAI — он запрещает `additionalProperties`. Поле `characteristics: dict[str, str]` под него не проходит (dict с произвольными ключами). Обход — обернуть тип в `AgentOutputSchema(CardDraft, strict_json_schema=False)`. Для локальных моделей (LM Studio, Ollama) это нормально; для прямого OpenAI API strict обязателен, и тогда dict пришлось бы переписать как `list[Characteristic]` с явной вложенной схемой.

---

## 5. Шаг 3. Добавляем tool

Пока агент — это «один вызов LLM с постобработкой». Сделаем шаг в сторону агентности: дадим ему инструмент — поиск по каталогу брендов, чтобы он подсказал, известный ли это бренд.

```python
# добавляем в demo.py
from agents import function_tool

BRAND_DB = {"bosch", "philips", "samsung", "xiaomi", "braun", "tdk"}


@function_tool
def is_known_brand(name: str) -> bool:
    """Проверяет, есть ли бренд в каталоге маркетплейса.

    Args:
        name: название бренда, как написано в описании поставщика
    """
    return name.lower() in BRAND_DB


tooled_agent = Agent(
    name="Card Drafter Tooled",
    instructions=(
        "Из описания поставщика сделай черновик карточки. "
        "Перед генерацией проверь через is_known_brand, есть ли бренд в каталоге. "
        "Если да — добавь в начало описания пометку «Официальный бренд»."
    ),
    model=MODEL_ID,
    tools=[is_known_brand],
    output_type=AgentOutputSchema(CardDraft, strict_json_schema=False),
)


async def main():
    result = await Runner.run(tooled_agent, SUPPLIER_TEXT)
    draft: CardDraft = result.final_output
    print(draft.model_dump_json(indent=2))

    #/show inspection: сколько было вызовов инструментов
    print("\n--- tool calls ---")
    for item in result.new_items:
        if item.type == "tool_call_item":
            print(item.raw_item)


if __name__ == "__main__":
    asyncio.run(main())
```

**Что здесь нового:**

- `@function_tool` — декоратор превращает обычную Python-функцию в агентский инструмент. Имя, описание, JSON Schema аргументов берутся из докстринга и type hints.
- В `tools=[...]` передаём список таких функций. Их можно вызывать сколько угодно — агент сам решает.
- `result.new_items` — лог всех шагов агентского цикла. Полезно для дебага и для трассировки.

**Для демки:** запустите с текстом поставщика, где бренд присутствует в `BRAND_DB` — посмотрите, что агент сначала вызовет `is_known_brand`, увидит `True`, и только потом сгенерирует карточку с пометкой. Это и есть агентский цикл: модель → tool → модель → финальный ответ.

---

## 6. Шаг 4 (опционально). Streaming

Агент из шагов 1-3 отвечает целиком в конце. В чат-варианте архитектуры хочется видеть токены по мере генерации. В SDK это делается через `run_streamed`:

```python
# добавляем в demo.py
from agents import Runner


async def stream_demo():
    result = Runner.run_streamed(structured_agent, SUPPLIER_TEXT)
    async for event in result.stream_events():
        # В chat_completions режиме SDK нормализует чанки в Responses-API-события.
        # Берём только response.output_text.delta — токены финального ответа.
        # Reasoning-дельты (response.reasoning_summary_text.delta) пропускаем —
        # это «размышления» модели, для демки они не нужны.
        if event.type == "raw_response_event":
            data = event.data
            if getattr(data, "type", None) == "response.output_text.delta":
                print(data.delta, end="", flush=True)


async def main():
    await stream_demo()


if __name__ == "__main__":
    asyncio.run(main())
```

**Что показать:**

- Токены печатаются по мере генерации — latency до первого токена vs. до полного ответа.
- Streaming в SDK — это про чтение потока от модели; транспорт до UI (WebSocket / SSE в FastAPI) — отдельная тема.
- Structured output + streaming одновременно: токены приходят как партиал JSON, финальный объект собирается в конце. Не парсите промежуточные дельты как JSON — они битые.

---

## 7. Шаг 5. Внешний API через .env

Все шаги 1-4 ходили в локальный LM Studio — ключ был `"lm-studio"`, прятать его не от кого. В реальном приложении модель живёт по внешнему API (Z.ai GLM, OpenAI, Yandex GPT), и ключ — секрет. Держать его в коде нельзя: утечёт через git, логи, трейсы. Выносим в `.env`.

**Стек этого шага:** `pydantic-settings` поверх `pydantic` — читает `.env`, валидирует типы, падает с понятной ошибкой, если ключа нет. Тот же модуль станет ядром конфигурации FastAPI-сервиса.

**1. Ставим зависимость:**

```bash
uv add pydantic-settings
```

**2. Конфиг через `BaseSettings`:**

```python
# env_config.py
from pydantic_settings import BaseSettings, SettingsConfigDict


class ExternalLLMSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="LLM_", extra="ignore")

    api_key: str
    model: str = "glm-5.2"
    base_url: str = "https://api.z.ai/api/paas/v4"


settings = ExternalLLMSettings()
```

`env_prefix="LLM_"` — поля читаются из `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL`. `api_key: str` без дефолта — если ключа нет, упадёт с `ValidationError` при импорте, а не посреди запроса.

**3. Шаблон `.env` (обязательно в `.gitignore`):**

```bash
LLM_API_KEY=...
LLM_MODEL=glm-5.2
LLM_BASE_URL=https://api.z.ai/api/paas/v4
```

**4. Агент на внешнем API:**

```python
# step5_external.py
import asyncio

from agents import Agent, AgentOutputSchema, Runner, set_tracing_disabled
from agents.models.openai_chatcompletions import OpenAIChatCompletionsModel
from openai import AsyncOpenAI

from common import SUPPLIER_TEXT, CardDraft
from env_config import settings

# В отличие от шагов 1-4, модель собираем явно — OpenAIChatCompletionsModel.
# Иначе SDK пытается разобрать префикс 'vendor/' как имя провайдера и падает
# с 'Unknown prefix'. Это общий момент для OpenAI-compatible провайдеров
# с составными именами моделей (OpenRouter, Together, Anyscale).
client = AsyncOpenAI(base_url=settings.base_url, api_key=settings.api_key)
model = OpenAIChatCompletionsModel(model=settings.model, openai_client=client)
set_tracing_disabled(True)

structured_agent = Agent(
    name="Card Drafter External",
    instructions=(
        "Сделай черновик карточки товара из описания поставщика. "
        "Верни СТРОГО JSON с этими полями и никаких других:\n"
        "- title (string): заголовок до 60 символов\n"
        "- description (string): описание на 3-4 предложения\n"
        "- characteristics (object): характеристики как {ключ: значение}\n"
        "- benefits (array of string): 3-5 преимуществ\n"
        "Никакого markdown-обрамления, только валидный JSON."
    ),
    model=model,
    output_type=AgentOutputSchema(CardDraft, strict_json_schema=False),
)


async def main():
    result = await Runner.run(structured_agent, SUPPLIER_TEXT)
    draft: CardDraft = result.final_output
    print(draft.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())
```

**Что важно проговорить со студентами:**

- `Agent(...)` структурно не изменился — поменялся только `model` (инстанс вместо строки) и источник конфига. Это и есть ценность абстракции OpenAI-compatible API: код один, провайдеры разные.
- Почему `OpenAIChatCompletionsModel` инстансом, а не `set_default_openai_client` + строка: в шагах 1-4 идентификатор модели простой (`gemma-4-e4b-it`), SDK его не парсит. У части провайдеров (OpenRouter, Together, Anyscale) имена составные (`vendor/model:variant`), и SDK пытается разобрать префикс. Явный инстанс модели обходит это и заодно делает конфигурацию самоочевидной. Для GLM на Z.ai имя `glm-5.2` простое, но паттерн остаётся единым для всех шагов с внешним API.
- **Нюанс с `json_schema` на не-OpenAI провайдерах:** Z.ai (как и большинство OpenAI-compatible провайдеров) не поддерживает strict-режим — для них схема в `output_type` это рекомендация, не ограничение. На практике GLM без явного описания полей возвращает JSON с другими именами (`name` вместо `title`, `advantages` вместо `benefits`) или оборачивает в markdown-рамки ` ```json ... ``` `. Поэтому в инструкциях агента мы дублируем схему: точные имена полей, типы, явный запрет на markdown. С OpenAI напрямую (strict=true) этого не нужно.
- `.env` обязательно в `.gitignore`. Прогон `git status` после создания `.env` не должен показывать его.
- `pydantic-settings` читает и из файла, и из переменных окружения. В Docker / CI переменные окружения перебивают `.env` — секреты прокидываются через секрет-сторы, не через файлы.
- Переключение провайдеров (Z.ai GLM ↔ OpenAI ↔ OpenRouter ↔ свой шлюз) — только `LLM_BASE_URL` и `LLM_MODEL` в `.env`. Код не трогаем.

**Мост в каркас проекта:** `env_config.py` — зародыш `app/core/config.py`. Там `Settings` будет включать и `LLM_API_KEY`, и `DATABASE_URL`, и параметры логирования — всё через тот же `BaseSettings`.

---

## 8. Что уносит студент

- Рабочий мини-агент на OpenAI Agents SDK: текст → Pydantic-схема карточки.
- Понимание, что code-подход — это ~12 строк, а не космос.
- Опыт настройки LM Studio как локального OpenAI API.
- Готовность к следующему шагу: этот же агент заживёт внутри FastAPI-эндпоинта, обернётся в `CardService` и получит retry / streaming-response / logging.

**Мост в каркас проекта:** дальше оборачиваем `demo.py` в FastAPI-приложение: `POST /draft-card` принимает текст поставщика, дёргает `Runner.run(structured_agent, ...)`, возвращает `CardDraft` как JSON. Так `demo.py` из этого файла станет ядром `app/services/card_service.py`.
