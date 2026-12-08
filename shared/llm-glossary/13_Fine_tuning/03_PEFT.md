# PEFT (Parameter Efficient Fine-Tuning)

## Определение

PEFT — это фреймворк от Hugging Face, который включает различные методы эффективного дообучения (LoRA, QLoRA, Prefix Tuning и др.).

## Методы в PEFT

```text
1. LoRA - Low-Rank Adaptation
   Самый популярный метод

2. QLoRA - Quantized LoRA
   LoRA + 4-bit квантизация

3. Prefix Tuning
   Добавляет обучаемый префикс к входу

4. Prompt Tuning
   Обучает только промпт

5. IA3 (Infused Adapter by Inhibiting and Amplifying Activation)
   Очень маленькие адаптеры

6. Adapters
   Маленькие модули между слоями
```

## Сравнение методов

```text
Метод              Параметры   Память  Качество   Сложность
LoRA               ~1%         +++     +++        Средняя
QLoRA              ~1%         ++++    ++         Высокая
Prefix Tuning      ~0.1%       ++++    ++         Низкая
Prompt Tuning      ~0.01%      +++++   +          Очень низкая
IA3                ~0.01%      +++++   +          Низкая
Adapters           ~5%         ++      +++        Средняя
```

## Реализация с PEFT

```python
from peft import get_peft_model, LoraConfig, PrefixTuningConfig
from transformers import AutoModelForCausalLM

model = AutoModelForCausalLM.from_pretrained("gpt2")

# Выбрать конфиг
config = LoraConfig(
    r=8,
    lora_alpha=16,
    target_modules=["c_attn"],
    lora_dropout=0.05,
)

# Или Prefix Tuning
config = PrefixTuningConfig(
    num_virtual_tokens=20,
)

# Применить
model = get_peft_model(model, config)

# Обучить
model.train()
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)

for epoch in range(num_epochs):
    for batch in dataloader:
        optimizer.zero_grad()
        outputs = model(**batch)
        loss = outputs.loss
        loss.backward()
        optimizer.step()

# Сохранить только адаптер
model.save_pretrained("adapter_weights")

# Загрузить позже
from peft import PeftModel
base_model = AutoModelForCausalLM.from_pretrained("gpt2")
model = PeftModel.from_pretrained(base_model, "adapter_weights")
```

## Комбинирование методов

```python
# LoRA + Quantization
bnb_config = BitsAndBytesConfig(load_in_4bit=True)
model = AutoModelForCausalLM.from_pretrained(..., quantization_config=bnb_config)

lora_config = LoraConfig(...)
model = get_peft_model(model, lora_config)

# Результат: QLoRA!
```

## Сохранение и загрузка

```python
# Сохранить только адаптер (несколько MB)
model.save_pretrained("my_adapter")

# Загрузить:
# Способ 1: С базовой моделью
from peft import PeftModel
base_model = AutoModelForCausalLM.from_pretrained("mistral-7b")
model = PeftModel.from_pretrained(base_model, "my_adapter")

# Способ 2: Слияние с базой
model = model.merge_and_unload()
model.save_pretrained("merged_model")
```

## Выбор метода

```text
Для новичков:
→ LoRA

Для ограниченной памяти:
→ QLoRA

Для максимальной эффективности:
→ Prefix Tuning или IA3

Для распределённого обучения:
→ LoRA
```

## Производительность

```text
Скорость обучения (относительно Full Fine-tuning):

LoRA: 2x-3x быстрее
QLoRA: 1x-2x быстрее (меньше параметров)
Prefix Tuning: 2x-4x быстрее
Prompt Tuning: 3x-5x быстрее (но хуже качество)
```

## Ресурсы

[PEFT GitHub](https://github.com/huggingface/peft)
