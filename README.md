<div align="center">

<a href="https://hexlet.io/?utm_source=github&utm_medium=link&utm_campaign=llm-examples">
    <picture>
        <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Hexlet/brand-assets/master/images/svg/hexlet_wordmark_white_rus.svg">
        <img src="https://raw.githubusercontent.com/Hexlet/brand-assets/master/images/svg/hexlet_wordmark_primary_rus.svg" alt="Хекслет" height="64">
    </picture>
</a>

# Материалы к курсам по LLM

[![Test](https://github.com/hexlet-components/llm-examples/actions/workflows/test.yml/badge.svg)](https://github.com/hexlet-components/llm-examples/actions/workflows/test.yml)
[![Check](https://github.com/hexlet-components/llm-examples/actions/workflows/check.yml/badge.svg)](https://github.com/hexlet-components/llm-examples/actions/workflows/check.yml)

</div>

Компонент создаёт и поддерживает команда [Хекслета](https://hexlet.io/?utm_source=github&utm_medium=link&utm_campaign=llm-examples), образовательного проекта.

Здесь лежат шаблоны, примеры, домашние задания и решения к курсам Хекслета о разработке приложений на LLM. Студент открывает каталог своего курса по ссылке из урока, клонирует репозиторий и делает практику в заготовке, а потом сверяется с решением. Уроки ссылаются на конкретные каталоги и файлы, поэтому переименование или перенос каталога ломает ссылки в уроках. Такая правка идёт вместе с правкой самих уроков.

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

В `template/` лежит заготовка с `TODO`, с неё начинается практика. В `example/` тот же код доделан до конца. В `homework/` лежит домашнее задание, а решение для самопроверки лежит в `homework/solution/` или, если отдельного решения нет, в `example/`. README курса говорит, какой каталог нужен к какому уроку.

Python-проекты собраны на [uv](https://docs.astral.sh/uv/) и Python 3.15. Версию задаёт `.python-version` в каталоге каждого проекта, а uv сам скачивает нужный Python и ставит зависимости из `pyproject.toml` и `uv.lock` командой `uv sync`. Почти всем курсам нужна ещё локальная модель с OpenAI-совместимым API, например LM Studio. Лайв-кодинг курса про инструменты действий собран на TypeScript и Node.js.

## Запуск

```sh
mise run setup
mise run test
```

`make <задача>` вызывает ту же задачу mise. `mise run test` по очереди прогоняет тесты и smoke-скрипты курсов, которым модель не нужна. Каждая проверка запускается и отдельно, например `mise run test:api-architecture`, полный список печатает `mise tasks`.

## Проверки

`mise run check` гоняет тот же набор, что CI: ruff, ссылки, workflows и секреты. CI дополнительно запускает каждую задачу `test:*` отдельным заданием.

Сервис политик курса про права в `mise run test` не входит: в раздаче нет трейсов `data/traces/*.log`, на которых строятся его проверки.

`requirements.txt` функций курса про Workflow выгружается из `uv.lock` командой `mise run requirements`, руками эти файлы не правятся. Задача `test:requirements` падает, если они отстали от лока.
