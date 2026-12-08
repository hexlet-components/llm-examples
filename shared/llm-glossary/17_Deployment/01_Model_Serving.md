# Model Serving (Развёртывание моделей)

## Определение

Model Serving — это процесс развёртывания обученной модели в production окружении для обслуживания запросов.

## Варианты развёртывания

### 1. Локальное (Local)

```text
Преимущества:
✓ Просто
✓ Полный контроль
✓ Бесплатно
✓ Приватность (нет облака)

Недостатки:
✗ Нужно мощное оборудование
✗ Нужно поддерживать
✗ Масштабирование сложно
✗ Нет redundancy

Используется для:
- Development
- Testing
- Малые нагрузки
```

### 2. Облачное (Cloud)

```text
Поставщики:
- OpenAI API
- Azure OpenAI
- Google Vertex AI
- AWS Bedrock

Преимущества:
✓ Масштабируется автоматически
✓ Не нужно поддерживать
✓ Redundancy встроена
✓ Pay-as-you-go

Недостатки:
✗ Дороговато
✗ Меньше контроля
✗ Задержка сети
✗ Данные в облаке (конфиденциальность)
```

### 3. Self-hosted (Собственный сервер)

```text
Инструменты:
- vLLM
- llama.cpp
- Text Generation WebUI

Преимущества:
✓ Контроль
✓ Дешевле чем облако на большие объемы
✓ Приватность
✓ Кастомизация

Недостатки:
✗ Нужна DevOps команда
✗ Расходы на оборудование
✗ Нужно масштабировать самому
```

## Архитектура serving

```text
Clients
  ↓
Load Balancer
  ↓ распределяет нагрузку
  ├─ Serving Instance 1 (GPU 1)
  ├─ Serving Instance 2 (GPU 2)
  └─ Serving Instance 3 (GPU 3)
      ↓
  Database (кэш)
  Vector Store
  Logging
```

## Реализация с vLLM

```python
from vllm import LLM, SamplingParams

# Загрузить модель
llm = LLM(
    model="mistral-7b",
    tensor_parallel_size=2,  # на 2 GPU
    gpu_memory_utilization=0.9,
)

# Параметры генерации
sampling_params = SamplingParams(
    temperature=0.7,
    top_p=0.95,
    max_tokens=128,
)

# Обслуживание
prompts = [
    "Что такое LLM?",
    "Как работает трансформер?",
]

outputs = llm.generate(prompts, sampling_params)

for output in outputs:
    print(output.outputs[0].text)
```

## REST API

```python
from fastapi import FastAPI
from vllm.entrypoints.openai.api_server import OpenAIApiServer

app = FastAPI()

# vLLM OpenAI-совместимый API
# Запрос:
# POST /v1/completions
# {
#     "model": "mistral-7b",
#     "prompt": "Что такое LLM?",
#     "max_tokens": 128
# }

# Ответ:
# {
#     "choices": [{
#         "text": "LLM это..."
#     }],
#     "usage": {...}
# }
```

## Масштабирование

```text
Вертикальное (Vertical):
- Купить более мощный GPU
- Простой но ограничено

Горизонтальное (Horizontal):
- Добавить больше инстансов
- Load balancer распределяет
- Лучше масштабируется

Auto-scaling:
- Автоматически добавлять/удалять инстансы
- На основе нагрузки
- Все облако поставщики поддерживают
```

## Мониторинг

```text
Метрики для отслеживания:
- Latency (TTFT, TBT)
- Throughput (TPS)
- GPU Utilization
- Memory Usage
- Error Rate
- Queue Length
```

## Best Practices

```text
✓ Кэшировать часто используемые запросы
✓ Батчировать запросы
✓ Использовать continuous batching
✓ Мониторить производительность
✓ Иметь redundancy
✓ Graceful shutdown для обновлений
✓ Rate limiting для защиты
```

## Ресурсы

[vLLM Documentation](https://docs.vllm.ai)
