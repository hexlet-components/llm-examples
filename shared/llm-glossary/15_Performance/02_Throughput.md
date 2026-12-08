# Throughput (Производительность системы)

## Определение

Throughput — это количество запросов или токенов, которые система может обработать в единицу времени.

## Виды Throughput

```text
1. Requests Per Second (RPS)
   Сколько запросов за секунду
   
   Пример: 
   - API может обработать 10 запросов/сек
   - За час: 36,000 запросов

2. Tokens Per Second (TPS)
   Сколько токенов за секунду
   
   Пример:
   - 100 TPS означает
   - За час: 360,000 токенов

3. Queries Per Second (QPS)
   То же что RPS в контексте запросов
```

## Формула

```text
Throughput = Количество токенов / Время

Пример:
Запрос с 100 input токенов
Ответ с 50 output токенов
Время выполнения: 2 сек

Throughput = 150 токенов / 2 сек = 75 TPS

Или:
 10 запросов за 1 сек
Throughput = 10 RPS
```

## Измерение

```python
import time
from collections import deque

class ThroughputMonitor:
    def __init__(self, window_size=60):
        self.tokens = deque()
        self.timestamps = deque()
        self.window_size = window_size
    
    def add_request(self, num_tokens, timestamp=None):
        if timestamp is None:
            timestamp = time.time()
        
        self.tokens.append(num_tokens)
        self.timestamps.append(timestamp)
        
        # Удалить старые данные за пределами окна
        while self.timestamps and self.timestamps[0] < timestamp - self.window_size:
            self.timestamps.popleft()
            self.tokens.popleft()
    
    def get_tps(self):
        if not self.timestamps:
            return 0
        
        total_tokens = sum(self.tokens)
        time_window = self.timestamps[-1] - self.timestamps[0]
        
        if time_window == 0:
            return 0
        
        return total_tokens / time_window

# Использование
monitor = ThroughputMonitor()

for i in range(100):
    num_tokens = 150  # 100 input + 50 output
    monitor.add_request(num_tokens)

print(f"Throughput: {monitor.get_tps():.2f} TPS")
```

## Оптимизация Throughput

### 1. Batch Processing

```text
Без батча:
Запрос 1: 0-100ms (GPU 10% utilization)
Запрос 2: 100-200ms
Запрос 3: 200-300ms

С батчем (размер 4):
Запросы 1-4: 0-100ms (GPU 80% utilization)
Запросы 5-8: 100-200ms

Результат: 4x лучше throughput!
```

### 2. Continuous Batching (vLLM)

```text
Запросы заканчиваются в разное время
Запрос 1: 50 токенов
Запрос 2: 30 токенов
Запрос 3: 40 токенов

Вместо ожидания пока все 3 закончатся:
Слой: req1(50) + req2(30) + req3(40) = GPU полная
Слой: req1(50) + req3(40) = GPU полная
Слой: req1(50) = GPU недоиспользована

Результат: GPU занята ~85% времени
```

### 3. Увеличить батч размер

```text
Батч размер 1: 50 TPS
Батч размер 4: 150 TPS (3x улучшение)
Батч размер 8: 200 TPS (4x улучшение)
Батч размер 32: 250 TPS (5x улучшение, но меньше)

Ограничения:
- GPU память
- Latency требования
```

### 4. Model Parallelism

```text
Одна модель на несколько GPU:
GPU 1: Слои 1-10
GPU 2: Слои 11-20
GPU 3: Слои 21-30

Плюсы: Может обработать больше запросов
Минусы: Сложнее, latency может вырасти
```

### 5. Tensor Parallelism

```text
Матричные операции на несколько GPU:
GPU 1: Первая половина матрицы
GPU 2: Вторая половина матрицы

Результат: Parallelизм вычислений
```

## Целевые значения

```text
Локальная модель (на ноутбуке):
- 5B модель: 5-10 TPS
- 13B модель: 1-5 TPS

Облачный сервис (vLLM):
- 7B модель: 100-500 TPS
- 70B модель: 50-200 TPS

Оптимальные требования:
- Chat API: 10-50 TPS достаточно
- Batch обработка: 100+ TPS желательно
```

## Ресурсы

[vLLM Performance](https://docs.vllm.ai)
