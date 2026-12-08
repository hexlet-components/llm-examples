# Qwen (Модели Alibaba)

## Определение

Qwen — это семейство больших языковых моделей от компании Alibaba, включая текстовые, мультимодальные и специализированные модели.

## Линейка моделей

```text
Qwen1.5 (2024)
- Размеры: 0.5B, 1.8B, 7B, 14B, 32B, 72B, 110B
- Качество: Конкурирует с Llama 3
- Лицензия: Open source (Apache 2.0)
- Особенности: Хорошо для азиатских языков

Qwen-VL (Vision Language)
- Мультимодальная модель
- Видит и анализирует изображения
- Размер: 7B, 32B

Qwen-Code
- Специализирована для кодирования
- Лучше в code generation
- Размер: 7B, 32B

Qwen-Math
- Для математических задач
- Улучшенное рассуждение
```

## Характеристики Qwen1.5

```text
Qwen1.5 7B
- MMLU: 65% (хорошо для 7B)
- Context: 32K токенов
- Языки: Китайский, английский, другие

Qwen1.5 72B
- MMLU: 78% (как Llama 2 70B)
- Context: 32K токенов
- Качество: Очень хорошо
```

## Как использовать

```bash
# Ollama
ollama run qwen:7b
ollama run qwen:72b-chat

# Hugging Face
from transformers import AutoModelForCausalLM, AutoTokenizer

model_name = "Qwen/Qwen1.5-7B"
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForCausalLM.from_pretrained(model_name)

# Генерация
inputs = tokenizer("Что такое ИИ?", return_tensors="pt")
outputs = model.generate(**inputs)
```

## Преимущества

```text
✓ Высокое качество
✓ Open source
✓ Отличная поддержка азиатских языков
✓ Мультимодальные варианты
✓ Хорошее соотношение размер/качество
```

## Сравнение

```text
vs Llama 3:
- Qwen часто лучше на китайском
- Llama 3 лучше на английском
- Схожее качество

vs Mistral:
- Mistral часто быстрее
- Qwen часто точнее
- Похожее общее качество
```

## Ресурсы

[Alibaba Qwen](https://github.com/QwenLM)
