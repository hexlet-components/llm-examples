# In-context Learning (Обучение в контексте)

## Определение

In-context Learning — это способность LLM учиться на примерах, предоставленных в контексте (промпте), без дополнительного обучения модели.

## Как это работает

```text
Few-shot обучение:
1. Предоставить примеры в контексте
2. Модель видит паттерны
3. Применить к новому примеру

Пример:
Примеры:
- "happy" → позитивный
- "sad" → негативный
- "angry" → негативный

Новый пример:
- "joyful" → ?
Ответ: позитивный (без переобучения!)
```

## Количество примеров

```text
Zero-shot (0 примеров):
Промпт: "Классифицируй эмоцию: 'joyful'"
Ответ полагается на обучение модели

One-shot (1 пример):
Промпт:
"happy → позитивный
joyful → ?"

Few-shot (2-8 примеров):
Промпт:
"happy → позитивный
sad → негативный
angry → негативный
joyful → ?"
```

## Примеры

### Translation (Перевод)

```text
Промпт:
"Translate English to French:
'hello' = 'bonjour'
'goodbye' = 'au revoir'
'thank you' = ?"

Ответ: merci
```

### Question Answering

```text
Контекст:
"Paris is the capital of France.
Berlin is the capital of Germany.

Q: What is the capital of Italy?
A: Rome"

Модель вывела паттерн и ответила правильно.
```

### Code Generation

```text
Примеры:
def add(a, b):
    return a + b

def multiply(a, b):
    return a * b

def divide(a, b):
    # написать функцию

Модель сгенерирует:
    return a / b
```

## Почему это работает?

```text
1. Трансформер может явно сравнивать примеры
2. Механизм внимания находит сходства
3. Модель "понимает" паттерн

GPT-3 исследование показало:
- Большие модели лучше работают с in-context learning
- Качество растёт с количеством примеров
- Порядок примеров важен
```

## Оптимизация In-context Learning

```python
# Правильный порядок примеров
examples = [
    {"input": "easy_example", "output": "expected"},  # Простые первыми
    {"input": "medium_example", "output": "expected"},
    {"input": "hard_example", "output": "expected"},   # Сложные последними
]

# Разнообразие примеров помогает
examples = [
    {"input": "positive_case", "output": "result1"},
    {"input": "negative_case", "output": "result2"},
    {"input": "edge_case", "output": "result3"},
]
```

## Ограничения

```text
✗ Работает лучше с большими моделями
✗ Может быть нестабильно
✗ Требует точных примеров
✗ Не заменяет fine-tuning для сложных задач
✗ Потребляет токены контекста
```

## Best Practices

```text
✓ Использовать репрезентативные примеры
✓ Включить различные случаи
✓ Обратить внимание на формат
✓ Не переполнять контекст примерами
✓ Проверять вывод на validation set
```

## Ресурсы

[In-context Learning and Induction Heads](https://arxiv.org/abs/2209.11895)
