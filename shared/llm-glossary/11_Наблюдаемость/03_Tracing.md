# Tracing (Трассировка)

## Определение

Tracing — это логирование и отслеживание всех действий и запросов агента или LLM системы для отладки и анализа.

## Что трассируется

```text
1. Запросы
   - Входные параметры
   - Модель использованная
   - Параметры (temperature, max_tokens)

2. Операции
   - Вызовы функций
   - API запросы
   - Операции БД

3. Результаты
   - Генерированный текст
   - Использованные токены
   - Время выполнения

4. Ошибки
   - Исключения
   - Timeout
   - Валидационные ошибки
```

## Инструменты

### Langfuse

```python
from langfuse import Langfuse

langfuse = Langfuse()

# Трассирование запроса
trace = langfuse.trace(
    name="chat",
    input={"message": "Привет"}
)

# Логирование операции
span = trace.span(
    name="llm_call",
    input={"model": "gpt-4"}
)

# Завершение
span.end(
    output={"response": "Здравствуй!"}
)

trace.end()
```

### OpenTelemetry

```python
from opentelemetry import trace, metrics
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.trace import TracerProvider

# Инициализация
jaeger_exporter = JaegerExporter()
trace.set_tracer_provider(TracerProvider())
trace.get_tracer_provider().add_span_processor(...)

tracer = trace.get_tracer(__name__)

# Использование
with tracer.start_as_current_span("llm_operation") as span:
    response = model.generate(prompt)
    span.add_event("generated_response")
```

## Использование

```text
Отладка:
- Найти медленные операции
- Выявить ошибки
- Понять flow выполнения

Мониторинг:
- Отслеживать производительность
- Алерты на проблемы
- Анализ тренда

Оптимизация:
- Найти bottlenecks
- Улучшить производительность
- Оптимизировать затраты
```

## Вывод данных

```text
Dashboard:
- Визуализация трассировки
- Фильтрация по параметрам
- Анализ тренда

Экспорт:
- JSON формат
- CSV для анализа
- API доступ
```

## Ресурсы

[Langfuse Tracing](https://langfuse.com)
