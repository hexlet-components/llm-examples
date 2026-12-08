# Gemma (Модели Google)

## Определение

Gemma — это семейство открытых языковых моделей от Google, основанные на той же технологии, что и Gemini.

## Модели Gemma

```text
Gemma (2024)
- Размер: 2B, 7B
- Качество: Хорошее для размера
- Context: 8K токенов

Gemma 2
- Размер: 9B, 27B
- Улучшенная архитектура
- Context: 8K токенов
- Производительность: Улучшена
```

## Характеристики Gemma

```text
Gemma 2 9B
- MMLU: 70% (как Llama 2 13B)
- Context: 8K токенов
- Скорость: Быстрая
- Особенности: Оптимизирована для инференса

Gemma 2 27B
- MMLU: 77% (высокое качество)
- Производительность: Отличная
- Использование памяти: Эффективное
- Скорость: Хорошая на GPU
```

## Особенности

```text
✓ От Google
  Основана на Gemini технологии

✓ Open Source
  Apache 2.0 лицензия

✓ Эффективность
  Хорошее соотношение качество/размер

✓ Поддержка разных платформ
  Ollama, Hugging Face, Google Cloud
```

## Использование

```bash
# Ollama
ollama run gemma:7b

# Google Colab (бесплатно с GPU)
# Можно запустить Gemma прямо в облаке

# Hugging Face
from transformers import AutoModelForCausalLM
model = AutoModelForCausalLM.from_pretrained("google/gemma-2-9b")
```

## Ресурсы

[Google AI Gemma](https://ai.google.dev/gemma)
