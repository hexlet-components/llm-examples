# A/B Testing (Тестирование вариантов)

## Определение

A/B Testing — это метод сравнения двух вариантов (A и B) для определения, какой работает лучше на реальных пользователях.

## Почему это важно для LLM?

```text
Вопрос: Какой промпт лучше?
- Вариант A: "Ответь кратко"
- Вариант B: "Ответь очень кратко, в 1 предложение"

Без A/B теста: гадаем
С A/B тестом: знаем точно какой лучше

Результат: лучший user experience
```

## Как это работает

```text
1. Разделение пользователей
   50% → Вариант A
   50% → Вариант B

2. Сбор метрик
   - User satisfaction (оценка)
   - Latency
   - Error rate
   - User retention

3. Статистический анализ
   - Вариант A: avg score 4.2
   - Вариант B: avg score 4.5
   - Разница значима? (p-value < 0.05)

4. Вывод
   Вариант B лучше с вероятностью 95%
```

## Пример для LLM приложения

```text
Гипотеза:
"Chain of Thought промпт улучшает качество на 5%"

Вариант A (контрол):
System: "Ты помощник. Помогай пользователю."

Вариант B (эксперимент):
System: "Ты помощник. Думай пошагово. Объясни рассуждения."

Метрики:
- Accuracy на тестовом наборе
- User satisfaction score
- Latency

Результат:
- A: 85% accuracy, 4.2 rating, 1.2 sек
- B: 89% accuracy, 4.6 rating, 1.5 сек

Вывод: B лучше (немного медленнее, но выше качество)
```

## Реализация

```python
import random
from typing import List
import numpy as np

class ABTest:
    def __init__(self, variant_a_fn, variant_b_fn, split=0.5):
        self.variant_a = variant_a_fn
        self.variant_b = variant_b_fn
        self.split = split
        self.results_a = []
        self.results_b = []
    
    def run(self, inputs: List[str]):
        for inp in inputs:
            # Случайно выбрать вариант
            if random.random() < self.split:
                result = self.variant_a(inp)
                self.results_a.append(result)
            else:
                result = self.variant_b(inp)
                self.results_b.append(result)
        
        return self.get_results()
    
    def get_results(self):
        if not self.results_a or not self.results_b:
            return "Недостаточно данных"
        
        avg_a = np.mean(self.results_a)
        avg_b = np.mean(self.results_b)
        
        improvement = ((avg_b - avg_a) / avg_a) * 100
        
        return {
            "variant_a_avg": avg_a,
            "variant_b_avg": avg_b,
            "improvement": improvement,
            "count_a": len(self.results_a),
            "count_b": len(self.results_b),
        }

# Использование
def variant_a(prompt):
    return model.generate(prompt, temperature=0.7)

def variant_b(prompt):
    return model.generate(prompt, temperature=0.5)

test = ABTest(variant_a, variant_b)
results = test.run(test_prompts)

print(f"Улучшение: {results['improvement']:.2f}%")
```

## Статистическая значимость

```text
Размер выборки:
- Маленькая выборка: риск ошибки больше
- Большая выборка: уверенность больше

P-value:
- p < 0.05: результат значим (95% уверенность)
- p > 0.05: может быть случайность

Доверительный интервал:
- 95% CI: от 3.2 до 4.8 (B лучше A)
```

## Типы метрик

```text
Для LLM:
1. Количественные
   - Accuracy
   - Latency
   - Cost per request

2. Качественные
   - User satisfaction (1-5)
   - Thumbs up/down
   - Comments

3. Поведенческие
   - Click-through rate
   - Retention
   - Usage frequency
```

## Ошибки при A/B тестировании

```text
❌ Остановить тест рано (premature stopping)
❌ Запустить несколько тестов без коррекции (multiple testing)
❌ Изменить гипотезу после результатов (HARKing)
❌ Неправильное разделение пользователей
❌ Недостаточный размер выборки
```

## Лучшие практики

```text
✓ Четко определить гипотезу ДО теста
✓ Определить размер выборки заранее
✓ Случайное распределение пользователей
✓ Избежать других изменений во время теста
✓ Документировать все результаты
✓ Анализировать субдоменты (по возрасту, регионе и т.д.)
```

## Ресурсы

[A/B Testing for Data Scientists](https://www.udacity.com)
