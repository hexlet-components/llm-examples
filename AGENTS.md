# AGENTS.md

Репозиторий создан по шаблону `hexlet-components/component-template` и несёт его общий слой проверок из [dev-quality-gates](https://github.com/mokevnin/dev-quality-gates): mise, hk, commitlint, rumdl, typos, lychee, jactionlint и betterleaks. Стековые проверки здесь это ruff и тесты курсов в `mise.toml`.

## Что ломается при правке

Уроки LLM-курсов Хекслета ссылаются на каталоги и файлы этого репозитория: `llm-<курс>/template`, `example`, `homework`, `homework/solution`, `shared/hexlet-kb`. Переименование или перенос такого пути ломает ссылку в уроке, поэтому он меняется вместе с уроками в `hexlethq/courses/ru/llm_*_course`.

## Python

Каждый Python-проект живёт отдельно: свой `pyproject.toml`, `uv.lock` и `.python-version`. uv ищет `.python-version` только в каталоге проекта, поэтому файл лежит в каждом проекте, а не в корне. Версия Python совпадает с образом `images/python` из hexlet-exercise-kit.

Зависимости функций Yandex Cloud курса про Workflow живут в группах `reranker` и `tickets` проекта `llm-workflow-pipelines/workflow`. Их `requirements.txt` выгружает `mise run requirements`, руками эти файлы не правятся. Нижняя граница Python в этом проекте 3.12, потому что функции работают на рантайме `python312`.

## Проверки

`mise run check` гоняет линт, ссылки, workflows и секреты, `mise run test` по очереди прогоняет тесты и smoke-скрипты курсов без модели. Заготовки обязаны содержать `TODO`, это проверяет `test:templates`. Сервис политик (`test:policies`) не входит в `test`, пока в раздаче нет его трейсов `data/traces/*.log`.

В материалах не остаётся идентификаторов облака, токенов и личных данных автора. Вместо них стоят заглушки вида `<folder-id>` и `<bot-token>`.
