# KV Cache (Кэш ключей и значений)

## Определение

KV Cache — это кэширование вычисленных значений ключей и значений (K и V матрицы) в трансформер модели для ускорения генерации токенов.

## Как это работает

```text
Трансформер архитектура:
Input -> Q, K, V вычисления -> Attention -> Output

Без KV Cache:
Токен 1: Compute K,V для токена 1
Токен 2: Compute K,V для токенов 1 и 2 (ПОВТОР!)
Токен 3: Compute K,V для токенов 1, 2, 3 (ПОВТОР!)
...
Проблема: Много повторных вычислений

С KV Cache:
Токен 1: Compute K,V для токена 1, сохранить
Токен 2: Взять K,V для 1 из cache, compute для 2
Токен 3: Взять K,V для 1,2 из cache, compute для 3
...
Результат: Больше не перевычисляем!
```

## Ускорение

```text
Без KV Cache:
- Генерация 100 токенов: ~10 секунд

С KV Cache:
- Генерация 100 токенов: ~2 секунд (5x ускорение!)

Почему такая разница:
- Первый токен: медленный (новые вычисления)
- Остальные токены: быстрые (только кэш)
```

## Использование памяти

```text
KV Cache требует дополнительную память:
- Для каждого слоя
- Для каждого head
- Для всей последовательности

Пример:
Llama 7B с контекстом 2K:
- Без KV Cache: ~14GB памяти
- С KV Cache: ~20GB памяти (но 5x быстрее)

Оптимизация:
- Quantized KV Cache (int8): экономит память
- Grouped-Query Attention: уменьшает размер KV
```

## Реализация

```python
# PyTorch с использованием KV cache
from transformers import AutoModelForCausalLM

model = AutoModelForCausalLM.from_pretrained("llama-7b")

# Генерация с KV cache (автоматически)
outputs = model.generate(
    input_ids,
    use_cache=True,  # Включить KV cache
    max_new_tokens=100
)
```

## Инструменты

```text
vLLM
- Автоматическое управление KV cache
- Continuous batching

llama.cpp
- Встроенная поддержка KV cache
- Контроль размера

Ollama
- Автоматическое использование
- Видимые параметры
```

## Ресурсы

[KV Cache Optimization](https://huggingface.co/docs)
