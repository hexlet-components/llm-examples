# Cost Tracking (Контроль затрат)

## Определение

Cost Tracking — это отслеживание и анализ затрат на использование LLM API и сервисов.

## Расчёт затрат

```text
Основная формула:
Total Cost = (Input Tokens × Input Price) + (Output Tokens × Output Price)

Пример с GPT-4:
Input Price: $0.03 per 1K tokens
Output Price: $0.06 per 1K tokens

Запрос:
- Input: 500 tokens
- Output: 250 tokens

Стоимость:
- Input: 500 × (0.03 / 1000) = $0.015
- Output: 250 × (0.06 / 1000) = $0.015
- Total: $0.03
```

## Отслеживание затрат

```python
import openai
from decimal import Decimal

class CostTracker:
    def __init__(self):
        self.total_cost = Decimal('0')
        self.input_tokens = 0
        self.output_tokens = 0
    
    def track_request(self, response, model="gpt-4"):
        # Цены за 1K токенов
        prices = {
            "gpt-4": {"input": Decimal('0.03'), "output": Decimal('0.06')},
            "gpt-3.5-turbo": {"input": Decimal('0.0015'), "output": Decimal('0.002')},
        }
        
        input_tokens = response.usage.prompt_tokens
        output_tokens = response.usage.completion_tokens
        
        input_cost = (input_tokens * prices[model]["input"]) / 1000
        output_cost = (output_tokens * prices[model]["output"]) / 1000
        request_cost = input_cost + output_cost
        
        self.total_cost += request_cost
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        
        return request_cost
    
    def get_summary(self):
        return {
            "total_cost": str(self.total_cost),
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.input_tokens + self.output_tokens
        }

# Использование
tracker = CostTracker()
response = openai.ChatCompletion.create(...)
cost = tracker.track_request(response)
print(f"Request cost: ${cost:.4f}")
print(f"Total: {tracker.get_summary()}")
```

## Оптимизация затрат

```text
1. Выбор модели
   - Используйте GPT-3.5 вместо GPT-4 для простых задач
   - Экономия: 10x дешевле

2. Сокращение токенов
   - RAG вместо большого контекста
   - Сжатие истории
   - Экономия: 50%+

3. Кэширование результатов
   - Сохранить результаты запросов
   - Переиспользовать при похожих запросах
   - Экономия: 80%+

4. Батчинг
   - Группировать запросы
   - Часто не используется для LLM

5. Правильные параметры
   - max_tokens только нужное количество
   - Экономия: 30%+

Пример оптимизации:
До: $1000/месяц с GPT-4 и большим контекстом
После: $100/месяц с GPT-3.5 + RAG + кэширование
```

## Инструменты

```text
Langfuse
- Автоматический tracking
- Dashboard с затратами
- Прогноз на месяц

OpenAI Dashboard
- Встроенная статистика
- Usage monitoring
- API key limits

Billing System
- Собственный tracking
- Более гибкий контроль
```

## Мониторинг и алерты

```text
✓ Установить дневной лимит
✓ Создать алерт при превышении
✓ Регулярно анализировать затраты
✓ Идентифицировать inefficient операции
✓ Прогнозировать месячные затраты
```

## Ресурсы

[OpenAI Usage Dashboard](https://platform.openai.com)
