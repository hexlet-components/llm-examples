# LLM Observability (Наблюдаемость LLM)

## Определение

LLM Observability — это набор инструментов и методик для мониторинга, отладки и анализа LLM систем в production.

## Что нужно мониторить

```text
1. Качество ответов
   - Точность
   - Релевантность
   - Галлюцинации

2. Производительность
   - Latency (время ответа)
   - Throughput (кол-во запросов в сек)
   - Token usage

3. Затраты
   - API cost
   - Использование модели
   - Оптимизация

4. Пользовательское поведение
   - Популярные вопросы
   - Паттерны использования
   - Feedback
```

## Инструменты

```text
Langfuse
- Трассировка запросов
- Анализ затрат
- Метрики качества

OpenTelemetry
- Стандартный формат логирования
- Интеграция с любыми системами

New Relic
- Enterprise monitoring
- Real-time alerts

DataDog
- Комплексный мониторинг
- Интеграция со всеми сервисами
```

## Примеры мониторинга

```python
from langfuse import Langfuse

langfuse = Langfuse()

# Логирование запроса
trace = langfuse.trace(
    name="chat_request",
    input={"message": "Привет"},
    output={"response": "Здравствуй!"},
    model="gpt-4"
)

# Анализ затрат
tokens_used = response.usage.total_tokens
cost = tokens_used * price_per_token
```

## KPI для мониторинга

```text
- Response Time: < 2 сек (target)
- Success Rate: > 98%
- Cost per Request: Тренд снижения
- User Satisfaction: > 4/5 (если есть feedback)
- Hallucination Rate: < 5%
```

## Ресурсы

[Langfuse](https://langfuse.com)
