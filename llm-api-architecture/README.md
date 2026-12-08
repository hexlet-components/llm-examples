# LLM API в приложении. Построение архитектуры

Пайплайн карточки товара как приложение со слоями, фоновой очередью на RabbitMQ и Celery и устойчивым выполнением на Temporal.

| Каталог | Что внутри |
| --- | --- |
| [`practice.md`](practice.md) | пошаговый разбор приложения |
| [`template/`](template/) | каркас приложения с `TODO` и тестами |
| [`example/`](example/) | готовое приложение, его разбирает урок «Разбор примера» |
| [`homework/`](homework/) | задание, решение для сверки лежит в `example/` |

Инфраструктура поднимается из `docker-compose.yml`, команды собраны в `Makefile`. Тесты подменяют агентов и запускаются без модели.

```bash
cd example
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```
