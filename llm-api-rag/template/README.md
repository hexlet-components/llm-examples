# Демо OpenAI Agents SDK — шаблон для самостоятельной работы

Заготовка к `../practice.md`. Та же структура файлов, что в `../example/`, но тела функций и классов пустые — нужно заполнить `TODO` по подсказкам. Запуск без заполнения валится с `NotImplementedError` и ссылкой на решение.

## Как пользоваться

1. Прочитай `../practice.md` §2-6 — там лежит весь код по шагам.
2. Заполни `common.py` (конфиг уже подставлен, нужно описать `CardDraft`, реализовать `setup_llm_client` и `is_known_brand`).
3. Идём по файлам: `step1_basic.py` → `step2_structured.py` → `step3_tools.py` → `step4_streaming.py`. Каждый шаг собирает на предыдущем.
4. Если застрял — подсмотри в `../example/`.

## Запуск

Окружение и команды те же, что в `../example/README.md`. Кратко:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# LM Studio должен быть запущен на :1234, MODEL_ID вписан в common.py
python step1_basic.py
```

## Что нужно реализовать

| Файл | Задача |
|---|---|
| `common.py` | `setup_llm_client()`, поля `CardDraft`, функция `is_known_brand` |
| `step1_basic.py` | `Agent(...)`, `Runner.run(...)`, печать `final_output` |
| `step2_structured.py` | `output_type=CardDraft`, печать `model_dump_json` |
| `step3_tools.py` | `tools=[is_known_brand]`, инспекция `result.new_items` |
| `step4_streaming.py` | `Runner.run_streamed(...)`, цикл по `stream_events()` |
