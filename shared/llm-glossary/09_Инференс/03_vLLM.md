# vLLM (Высокопроизводительный инференс)

## Определение

vLLM — это высокопроизводительный сервер инференса для больших языковых моделей, оптимизированный для максимальной пропускной способности.

## Основные особенности

```text
✓ KV Cache Optimization
  - Кэширование промежуточных вычислений
  - 10x ускорение на длинных последовательностях

✓ Continuous Batching
  - Объединение запросов автоматически
  - Лучшее использование GPU

✓ Tensor Parallelism
  - Распределение модели между GPU
  - Для больших моделей

✓ Pipeline Parallelism
  - Распределение слоёв между GPU
  - Для очень больших моделей
```

## Производительность

```text
vLLM vs Standard PyTorch:
- Throughput: 24x больше
- Latency: 40% меньше
- GPU Memory: Более эффективно

Примеры:
- Llama 7B: 1000+ requests/sec
- Llama 70B: 100+ requests/sec (на 8xGPU)
```

## Установка и использование

```bash
# Установка
pip install vllm

# Запуск сервера
python -m vllm.entrypoints.openai_compatible_server \
  --model meta-llama/Llama-2-7b-hf

# Использование (совместимо с OpenAI API)
curl http://localhost:8000/v1/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "meta-llama/Llama-2-7b-hf",
       "prompt": "Hello, my name is"}'
```

## Интеграция с приложениями

```python
from vllm import LLM, SamplingParams

llm = LLM(model="meta-llama/Llama-2-7b-hf")
sampling_params = SamplingParams(temperature=0.7, top_p=0.95)

outputs = llm.generate(
    ["Что такое Python?"],
    sampling_params
)

for output in outputs:
    print(output.outputs[0].text)
```

## Когда использовать

```text
Используйте vLLM если:
✓ Много одновременных запросов
✓ Нужна высокая пропускная способность
✓ Локальный или свой сервер
✓ Интеграция с приложением

Используйте API если:
✓ Низкий объём запросов
✓ Не хотите управлять серверами
✓ Нужны разные модели
```

## Сравнение с другими

```text
vLLM
- Самая быстрая пропускная способность
- Komplexna в развёртывании

TensorRT-LLM
- Специфично для NVIDIA
- Может быть быстрее vLLM

SGLang
- Специфична для агентов
- Меньше пропускная способность
```

## Ресурсы

[vLLM GitHub](https://github.com/vllm-project/vllm)
