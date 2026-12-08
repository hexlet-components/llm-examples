# Latency (Задержка ответа)

## Определение

Latency — это время, которое требуется системе для обработки запроса и возврата ответа пользователю.

## Виды задержки

```text
End-to-End Latency
├── Network latency
│   └── Время передачи данных
├── Processing latency
│   ├── Preprocessing: ~1ms
│   ├── Tokenization: ~5-10ms
│   ├── Model inference: ~100-1000ms
│   └── Postprocessing: ~5-10ms
└── Network latency (обратно)

Типичные значения для 7B модели:
- Первый токен: 50-100ms (TTFT)
- Последующие токены: 10-30ms (TBT)
- Полный ответ (50 токенов): 1-2 сек
```

## Измерение

```python
import time

start = time.time()
response = model.generate(prompt)
latency = time.time() - start

print(f"Latency: {latency*1000:.2f}ms")
```

## Оптимизация latency

### 1. KV Cache

```text
Без cache:
Генерирование каждого токена пересчитывает всё
50 токенов × 50 = 2500 операций

С KV Cache:
Кэшируются Key-Value матрицы
50 токенов = 50 операций (в 50 раз быстрее!)
```

### 2. Continuous Batching

```text
Старый подход:
Запрос 1: генерировать 50 токенов
Запрос 2: генерировать 30 токенов
Запрос 3: генерировать 40 токенов
Объединить после

Новый (Continuous Batching):
Слой 1: все 3 запроса
Слой 2: запросы 1,2 (3 закончился)
Слой 3: запрос 1 (2 закончился)
GPU задействована всегда!
```

### 3. Quantization

```text
fp32: 32 бита на число → медленно
fp16: 16 бит → 2x быстрее
int8: 8 бит → 4x быстрее
int4: 4 бита → 8x быстрее

Trade-off: качество немного падает
```

### 4. Speculative Decoding

```text
Большая модель генерирует медленно
Маленькая модель генерирует быстро

Идея:
1. Маленькая модель предсказывает 5 токенов
2. Большая модель проверяет (параллельно!)
3. Если совпадают - сохранить все 5
4. Если нет - вернуться назад

Результат: 2-3x ускорение при минимальной потере качества
```

## Цели latency

```text
Интерактивные приложения:
- < 100ms: Отлично (почти мгновенно)
- 100-500ms: Хорошо
- 500-2000ms: Приемлемо
- > 2000ms: Плохо

Batch приложения:
- < 5 сек: Отлично
- 5-30 сек: Хорошо
- > 30 сек: Работает
```

## Мониторинг

```python
import numpy as np

latencies = []
for i in range(100):
    start = time.time()
    response = model.generate(prompt)
    latencies.append((time.time() - start) * 1000)

print(f"Min: {np.min(latencies):.2f}ms")
print(f"Max: {np.max(latencies):.2f}ms")
print(f"Mean: {np.mean(latencies):.2f}ms")
print(f"P99: {np.percentile(latencies, 99):.2f}ms")
```

## TTFT vs TBT

```text
TTFT (Time To First Token):
- Время до первого токена
- Обычно медленнее (всё холодное)
- 50-200ms

TBT (Time Between Tokens):
- Время между последующими токенами
- Быстрее (KV Cache помогает)
- 10-50ms

Пример:
Ответ из 50 токенов
= TTFT (100ms) + TBT × 49 (25ms × 49)
= 100ms + 1225ms = 1325ms ≈ 1.3 сек
```

## Ресурсы

[vLLM Performance Tuning](https://docs.vllm.ai)
