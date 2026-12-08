# Quantization (Квантизация)

## Определение

Quantization — это метод сжатия модели путём снижения точности чисел (например, с float32 на int8), что уменьшает размер модели и улучшает скорость инференса.

## Как это работает

```text
Стандартное представление (float32):
3.14159 -> 32 бита

Квантизованное (int8):
3.14159 -> 8 бит

Уменьшение: В 4 раза!
```

## Типы квантизации

```text
1. Post-Training Quantization (PTQ)
   - Квантизация уже обученной модели
   - Быстро
   - Немного ниже качество

2. Quantization Aware Training (QAT)
   - Обучение с учётом квантизации
   - Дольше
   - Лучше качество
```

## Методы квантизации

```text
Symmetric Quantization
[float] -> scale -> [int] (пропорциональное)

Asymmetric Quantization
[float] -> scale + zero_point -> [int] (более гибко)

Per-channel Quantization
Каждый канал квантизируется отдельно
```

## Практические примеры

```text
Модель: Llama 3 70B
Размер в fp32: 140 GB
Размер в int8: 35 GB (4x меньше)
Размер в int4: 17.5 GB (8x меньше)

Результат:
- int8: -1-2% точность, 2x быстрее
- int4: -5-10% точность, 4x быстрее
```

## Использование в инструментах

```text
С Ollama:
ollama run llama2:7b-q4  # Квантизированная версия

С Hugging Face transformers:
from transformers import AutoModelForCausalLM
model = AutoModelForCausalLM.from_pretrained(
    "model_name",
    load_in_8bit=True  # Автоматическая int8 квантизация
)

С GPTQ:
AutoGPTQForCausalLM.from_quantized("GPTQ-model")
```

## Когда использовать

```text
Используйте квантизацию если:
✓ Ограничены в памяти
✓ Нужна скорость инференса
✓ Локальный запуск модели

Не используйте если:
✗ Нужна максимальная точность
✗ Модель критична для системы
✗ Много ошибок приемлемы
```

## Ресурсы

[HuggingFace Quantization](https://huggingface.co/docs)
