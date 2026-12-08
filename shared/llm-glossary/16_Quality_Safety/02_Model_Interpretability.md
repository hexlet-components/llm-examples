# Model Interpretability (Объяснимость модели)

## Определение

Model Interpretability — это способность понять, почему модель сделала определённое предсказание, какие признаки были важны.

## Почему это важно?

```text
Медицина:
- Модель предсказывает "болезнь"
- Врач нужно знать: почему?
- Какие симптомы были решающие?

Финансы:
- Модель отклонила заявку на кредит
- Заемщик имеет право знать почему
- GDPR требует объяснения

Судебная система:
- Модель предсказывает "рецидивист"
- Очень критично для справедливости
```

## Методы объяснимости

### 1. Attention Visualization

```text
Трансформер использует attention weights
Можно визуализировать какие слова внимание ищет

Пример:
"The cat sat on the mat"
При генерировании "sat":
- Внимание на "cat": 0.3
- Внимание на "on": 0.2
- Внимание на "the": 0.1

Графически: высокий вес = тёмный цвет
```

### 2. LIME (Local Interpretable Model-agnostic Explanations)

```text
Идея: Приблизить модель линейной функцией локально

1. Взять one предсказание
2. Генерировать возмущения (малые изменения)
3. Получить предсказания для возмущений
4. Подогнать линейную модель
5. Коэффициенты = важность признаков

Результат: Понятно почему модель предсказала
```

### 3. SHAP (SHapley Additive exPlanations)

```text
На основе теории игр (Shapley values)

Идея: 
- Признак вносит вклад в предсказание
- Сколько значит вклад?

Расчет:
- Проверить модель с признаком
- Проверить модель без признака
- Разница = вклад признака

Результат: Понять который признак важнее
```

### 4. Gradient-based methods

```text
Вычислить градиент выхода по входу

Формула:
∂output / ∂input

Интерпретация:
- Большой градиент = очень влияет на выход
- Малый градиент = мало влияет

Пример в NLP:
∂logits / ∂embeddings

Показывает какие токены влияют больше
```

## Реализация

### Attention Visualization

```python
import matplotlib.pyplot as plt
import numpy as np

# Assume attention_weights shape: (seq_len, seq_len)
tokens = ["The", "cat", "sat", "on", "the", "mat"]
attention = model.get_attention_weights()

plt.imshow(attention, cmap='viridis')
plt.xticks(range(len(tokens)), tokens, rotation=45)
plt.yticks(range(len(tokens)), tokens)
plt.colorbar()
plt.show()
```

### SHAP

```python
import shap

# Для классификации
explainer = shap.TreeExplainer(model)
shap_values = explainer.shap_values(X_test)

# Визуализировать
shap.summary_plot(shap_values, X_test)

# Для одного примера
shap.force_plot(
    explainer.expected_value,
    shap_values[0],
    X_test[0]
)
```

## Особенности в LLM

```text
LLM Интерпретабельность сложнее:
- Миллиарды параметров
- Многоуровневые вычисления
- Невероятно сложно визуализировать

Методы:
- Attention heads visualization
- Token importance scoring
- Neuron activation patterns
```

## Проблемы

```text
✗ Computationally expensive
✗ Иногда может вводить в заблуждение
✗ Локальное объяснение ≠ глобальное
✗ Разные методы дают разные результаты
```

## Лучшие практики

```text
✓ Использовать несколько методов
✓ Комбинировать с domain expertise
✓ Не полагаться только на одно объяснение
✓ Валидировать на known cases
✓ Документировать ограничения
```

## Ресурсы

[SHAP Documentation](https://shap.readthedocs.io)
