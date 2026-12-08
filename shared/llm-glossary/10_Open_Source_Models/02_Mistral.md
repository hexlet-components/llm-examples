# Mistral (Семейство моделей)

## Определение

Mistral — это семейство эффективных и мощных открытых языковых моделей от компании Mistral AI, известных своей производительностью и качеством.

## Модели Mistral

```text
Mistral 7B (2023)
- Параметры: 7 млрд
- Качество: Близко к Llama 2 13B
- Скорость: Очень быстрая
- Популярна: Широко используется

Mixtral 8x7B (2023)
- Архитектура: Mixture of Experts (MoE)
- Параметры: 8 экспертов по 7B = 56B активных
- Качество: Очень хорошо
- Эффективность: Быстрая несмотря на размер

Mistral Large (2024)
- Параметры: Большая модель
- Качество: Конкурирует с Claude, GPT-4
- Использование: Для сложных задач
```

## Характеристики

```text
Mistral 7B
- MMLU: 64% (хорошо для 7B)
- Context: 32K токенов
- Speed: ~100 tokens/sec на GPU
- Memory: ~15GB

Mixtral 8x7B
- MMLU: 70% (как Llama 2 70B)
- Context: 32K токенов
- Активные параметры: 12.9B (эффективнее)
- Speed: ~80 tokens/sec
```

## Как использовать

```bash
# Ollama
ollama run mistral
ollama run mixtral

# Together.ai API
curl https://api.together.xyz/inference/v1/chat/completions \
  -X POST \
  -H "Authorization: Bearer $TOGETHER_API_KEY"

# Hugging Face
from transformers import AutoModelForCausalLM
model = AutoModelForCausalLM.from_pretrained("mistralai/Mistral-7B")
```

## Преимущества

```text
✓ Высокое качество
✓ Эффективность (особенно Mixtral)
✓ Хороший контекст (32K)
✓ Open source
✓ Лучше для кода чем Llama
✓ Хорошая документация
```

## Сравнение

```text
vs Llama 3:
- Mistral часто быстрее
- Llama 3 немного лучше по качеству

vs Claude:
- Claude лучше
- Mistral дешевле

vs GPT-4:
- GPT-4 лучше
- Mistral можно запустить локально
```

## Ресурсы

[Mistral AI](https://mistral.ai)
