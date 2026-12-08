# Prompt Analytics (Анализ промптов)

## Определение

Prompt Analytics — это анализ эффективности промптов, отслеживание их использования и метрик качества.

## Что анализируется

```text
Использование:
- Сколько раз использован каждый промпт
- Какие пользователи используют
- Какие модели используются

Качество:
- Точность ответов
- User satisfaction
- Error rate

Производительность:
- Время генерации
- Использование токенов
- Стоимость

Тренды:
- Популярность промптов
- Улучшение качества
- Изменение затрат
```

## Инструменты

### Langfuse

```python
from langfuse import Langfuse

langfuse = Langfuse()

# Отслеживание промпта
for request in requests:
    trace = langfuse.trace(
        name="chat_completion",
        input={"prompt": request["prompt"]},
        output={"response": response},
        metadata={"prompt_version": "v1.0"}
    )
    
# Анализ dashboard
# Langfuse автоматически показывает метрики
```

### Custom Analytics

```python
import json
from datetime import datetime

# Логирование промптов
def log_prompt(prompt_name, prompt_text, model, response, user_rating=None):
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "prompt_name": prompt_name,
        "prompt_text": prompt_text,
        "model": model,
        "response": response,
        "user_rating": user_rating
    }
    
    with open("prompt_analytics.jsonl", "a") as f:
        f.write(json.dumps(log_entry) + "\n")

# Анализ
def analyze_prompts():
    ratings = []
    with open("prompt_analytics.jsonl", "r") as f:
        for line in f:
            entry = json.loads(line)
            if entry["user_rating"]:
                ratings.append(entry["user_rating"])
    
    avg_rating = sum(ratings) / len(ratings)
    print(f"Average user satisfaction: {avg_rating:.2f}/5")
```

## KPI

```text
Качество:
- Accuracy: % правильных ответов
- Satisfaction: Оценка пользователей (1-5)
- Error Rate: % ошибок

Использование:
- Frequency: Кол-во использований
- Users: Сколько пользователей
- Duration: Как часто обновляется

Стоимость:
- Cost per request: Цена за запрос
- Token efficiency: Tokeny на результат
- Total cost: Общая стоимость
```

## Лучшие практики

```text
✓ Версионировать промпты
✓ Отслеживать метаданные
✓ Собирать user feedback
✓ Регулярно анализировать
✓ A/B тестировать промпты
✓ Отслеживать ROI
```

## Ресурсы

[Langfuse Analytics](https://langfuse.com)
