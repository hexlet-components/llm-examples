# Материалы к курсам по LLM

Здесь лежат шаблоны, примеры, домашние задания и решения к курсам Хекслета о разработке приложений на LLM. Каждый курс занимает свой каталог, а общие данные лежат в `shared/`.

| Каталог | Курс |
| --- | --- |
| [`llm-api-rag`](llm-api-rag/) | Подходы к агентским системам. Каркас проекта |
| [`llm-api-architecture`](llm-api-architecture/) | LLM API в приложении. Построение архитектуры |
| [`llm-action-tools`](llm-action-tools/) | Инструменты действий. Контракты, подтверждения, идемпотентность и аудит |
| [`llm-action-permissions`](llm-action-permissions/) | Права и безопасность действий |
| [`llm-local-inference`](llm-local-inference/) | Локальный inference. Память, окно, квантизация и измерения |
| [`llm-fine-tuning`](llm-fine-tuning/) | Дообучение малых моделей |
| [`llm-apps-ai-studio`](llm-apps-ai-studio/) | LLM-приложения в AI Studio |
| [`llm-workflow-pipelines`](llm-workflow-pipelines/) | Workflow. Построение LLM-пайплайнов |
| [`shared/hexlet-kb`](shared/hexlet-kb/) | база знаний для агента поддержки, нужна курсам по AI Studio и Workflow |
| [`shared/llm-glossary`](shared/llm-glossary/) | словарь терминов LLM по категориям |

## Как устроен каталог курса

В `template/` лежит заготовка с `TODO`, с неё начинается практика. В `example/` тот же код доделан до конца. В `homework/` лежит домашнее задание, а решение для самопроверки лежит в `homework/solution/` или, если отдельного решения нет, в `example/`. README курса говорит, какой каталог нужен к какому уроку.

Сначала сделайте задание сами, потом сверьтесь с решением.

## Запуск

Python-проекты собраны на [uv](https://docs.astral.sh/uv/) и Python 3.15. Версию задаёт `.python-version` в каталоге каждого проекта, а uv сам скачивает нужный Python и ставит зависимости из `pyproject.toml` и `uv.lock` командой `uv sync` в каталоге проекта. Почти всем курсам нужна ещё локальная модель с OpenAI-совместимым API, например LM Studio. Курс про инструменты действий собран на TypeScript и Node.js. Команды запуска описаны в README каждого каталога.

## Проверки

CI прогоняет тесты и smoke-скрипты, которым модель не нужна. Те же проверки запускаются локально через [mise](https://mise.jdx.dev).

```bash
mise run test
```
