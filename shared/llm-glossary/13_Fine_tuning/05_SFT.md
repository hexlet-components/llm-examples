# SFT (Supervised Fine-tuning)

## Определение

SFT — это простое дообучение модели на примерах пара (input, expected_output) используя стандартную кросс-энтропию потерю.

## Как это работает

```text
Базовая модель: обучена на большом corpus
SFT: дообучаем на специальном датасете

Датасет SFT:
{
  "input": "Что такое LLM?",
  "output": "LLM это большая языковая модель..."
},
{
  "input": "Объясни нейросеть",
  "output": "Нейросеть это..."
},
...

Процесс:
1. Модель генерирует output
2. Сравниваем с expected_output
3. Вычисляем loss
4. Обновляем веса

Loss = CrossEntropy(predicted, expected)
```

## Процесс

```text
Эпоха 1: Модель хорошо воспроизводит примеры
Эпоха 2: Становится лучше
Эпоха 3: Может переучиться на датасете SFT

Обычно:
- 1-3 эпохи достаточно
- Валидация на отдельном наборе
- Early stopping если качество падает
```

## Примеры SFT датасетов

```text
Инструкции:
{
  "instruction": "Напиши стихотворение про кота",
  "output": "Кот пушистый, кот волшебник..."
}

Диалоги:
{
  "conversations": [
    {"role": "user", "content": "Привет"},
    {"role": "assistant", "content": "Здравствуйте!"}
  ]
}

QA:
{
  "question": "Сколько планет в солнечной системе?",
  "answer": "8 планет"
}

Code:
{
  "prompt": "Напиши функцию для сортировки",
  "code": "def sort(arr):\n  return sorted(arr)"
}
```

## Реализация

```python
from transformers import AutoModelForCausalLM, TrainingArguments, Trainer
import torch

# Датасет
class SFTDataset(torch.utils.data.Dataset):
    def __init__(self, data, tokenizer):
        self.data = data
        self.tokenizer = tokenizer
    
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        item = self.data[idx]
        
        # Объединить input и output
        text = f"{item['input']}\n{item['output']}"
        
        # Токенизировать
        encodings = self.tokenizer(
            text,
            truncation=True,
            max_length=512,
            padding="max_length"
        )
        
        return {
            "input_ids": torch.tensor(encodings["input_ids"]),
            "attention_mask": torch.tensor(encodings["attention_mask"]),
            "labels": torch.tensor(encodings["input_ids"])  # Predicting same as input
        }

# Модель и обучение
model = AutoModelForCausalLM.from_pretrained("gpt2")
tokenizer = AutoTokenizer.from_pretrained("gpt2")

dataset = SFTDataset(sft_data, tokenizer)

training_args = TrainingArguments(
    output_dir="./results",
    num_train_epochs=3,
    per_device_train_batch_size=8,
    per_device_eval_batch_size=8,
    warmup_steps=500,
    weight_decay=0.01,
    logging_dir="./logs",
    learning_rate=2e-5,
)

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=dataset,
    eval_dataset=eval_dataset,
)

trainer.train()
```

## SFT vs Pretrain

```text
Pretrain:
- Огромный датасет (100B+ токенов)
- Месяцы обучения
- Дорого ($1M-$10M+)
- Базовая модель

SFT:
- Меньший датасет (1B-100B токенов)
- Дни-недели обучения
- Дешевле ($1K-$100K)
- Специализированная модель
```

## Лучшие практики

```text
✓ Использовать качественный датасет
✓ Разнообразные примеры
✓ Правильный формат input/output
✓ Валидация на отдельном наборе
✓ Не переучивать (1-3 эпохи)
✓ Learning rate поменьше (2e-5 обычно)
✓ Batch size в зависимости от памяти

✗ Не смешивать разные форматы
✗ Не использовать слишком маленький датасет
✗ Не обучать долго
```

## Размер датасета

```text
10K примеров: базовое дообучение
50K примеров: хорошее специализирование
100K примеров: отличное специализирование
500K+ примеров: очень специализировано
```

## Ресурсы

[Instruction Tuning with GPT-3.5](https://arxiv.org/abs/2212.10560)
