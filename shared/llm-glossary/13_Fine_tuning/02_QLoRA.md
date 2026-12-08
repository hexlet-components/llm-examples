# QLoRA (Quantized LoRA)

## Определение

QLoRA — это комбинация квантизации и LoRA, позволяющая обучить большие модели на GPU с малой памятью (например, 24GB).

## Проблема

```text
LoRA хорошо, но:
- Сама модель занимает память в полной precision (16 или 32 бит)
- Для 7B модели это 14GB (fp16) или 28GB (fp32)
- Нужно оставить место для батча и оптимизатора

Решение: Квантизировать модель перед LoRA
```

## Как работает QLoRA

```text
Процесс:
1. Загрузить модель в 4-bit (квантизация)
   7B модель → ~2GB (вместо 14GB)

2. Добавить LoRA адаптеры
   ~50MB дополнительно

3. Обучить только адаптеры
   Сама модель остаётся квантизированной

Итого памяти: ~2.5GB!
(Вместо 14GB+ для LoRA без квантизации)
```

## Ключевые компоненты

### 4-bit Quantization

```text
Оригинальный вес: 16 бит
Квантизованный: 4 бита (в 4 раза меньше)

Потеря качества: ~0-1%
```

### Double Quantization

```text
Даже константы квантизации квантизуются
Сохраняет ещё ~0.1GB
```

### Paged Optimizers

```text
Используется CPU память для хранения состояния оптимизатора
Когда нужно - передаётся на GPU

Экономит GPU память ещё на ~30%
```

## Реализация

```python
from peft import prepare_model_for_kbit_training, LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, BitsAndBytesConfig
import torch

# Конфигурация квантизации
bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",  # нормальный float 4-bit
    bnb_4bit_compute_dtype=torch.float16,
    bnb_4bit_use_double_quant=True,  # double quantization
)

# Загрузить модель
model = AutoModelForCausalLM.from_pretrained(
    "mistral-7b",
    quantization_config=bnb_config,
    device_map="auto"
)

# Подготовить для обучения
model = prepare_model_for_kbit_training(model)

# Добавить LoRA
lora_config = LoraConfig(
    r=8,
    lora_alpha=16,
    target_modules=["q_proj", "v_proj"],
    lora_dropout=0.05,
    bias="none",
)

model = get_peft_model(model, lora_config)

# Обучение
trainer = Trainer(
    model=model,
    args=TrainingArguments(...),
    ...
)
trainer.train()
```

## Требования к памяти

```text
Сравнение для Mistral 7B:

Full Fine-tuning:
- Память: ~32GB
- Батч размер: 1
- Скорость: базовая

LoRA:
- Память: ~24GB
- Батч размер: 4
- Скорость: 2x

QLoRA:
- Память: ~5GB
- Батч размер: 32!
- Скорость: 3x (больше примеров в батче)
```

## Качество vs Память

```text
Качество:
Full Fine-tuning: 100%
LoRA: 99-100%
QLoRA: 98-99%

Рекомендация:
✓ QLoRA для быстрого прототипирования
✓ LoRA если нужно немного лучше
✓ Full Fine-tuning если критично качество
```

## Когда использовать

```text
Используйте QLoRA если:
✓ GPU с 24GB или меньше
✓ Нужно обучить несколько моделей быстро
✓ Затраты на облако критичны

Не используйте если:
✗ Есть GPU с 40GB+
✗ Критично качество до 1%
✗ Нужна максимальная скорость
```

## Ресурсы

[QLoRA: Efficient Finetuning of Quantized LLMs](https://arxiv.org/abs/2305.14314)
