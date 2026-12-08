# Self-Consistency (Самосогласованность)

## Определение

Self-Consistency — это техника, при которой модель генерирует несколько цепочек рассуждения для одной задачи, а затем выбирает наиболее часто встречающийся ответ.

## Как это работает

```text
Задача: "Если 5 + 5 = 10, то 10 + 10 = ?"

Генерация 1:
- 5 + 5 = 10
- 10 + 10 = 20 ✓

Генерация 2:
- 10 + 10 = 20 ✓

Генерация 3:
- 10 + 10 = 20 ✓

Результат: 20 (3 совпадения)
```

## Результаты

```text
На математических задачах:
- Zero-shot: 50% точность
- Chain of Thought: 65% точность
- Self-Consistency (5 попыток): 85% точность
```

## Примеры использования

```python
def self_consistency(question, num_generations=5):
    results = []
    
    for _ in range(num_generations):
        # Генерируем ответ с случайностью
        response = model.generate(
            question,
            temperature=0.7,  # Не 0, чтобы было разнообразие
            max_tokens=500
        )
        results.append(response)
    
    # Выбираем наиболее частый ответ
    most_common = max(set(results), key=results.count)
    return most_common
```

## Преимущества

```text
✓ Лучшая точность
✓ Особенно для логики и математики
✓ Работает с любой моделью
```

## Недостатки

```text
✗ Требует N раз больше запросов (cost N раз больше)
✗ Медленнее
✗ Может не помочь для творческих задач
```

## Ресурсы

[Prompting Guide](https://www.promptingguide.ai)
