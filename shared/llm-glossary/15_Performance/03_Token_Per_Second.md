# Token Per Second (TPS)

## Определение

Token Per Second (TPS) — это скорость, с которой модель генерирует токены в секунду.

## Вычисление TPS

```text
Формула:
TPS = Количество сгенерированных токенов / Время генерации (сек)

Пример:
Ответ: 100 токенов
Время: 2 секунды
TPS = 100 / 2 = 50 TPS

Интерпретация:
- 50 TPS: примерно 150 символов/сек
- Это ~750 слов/минуту
```

## Типичные значения

```text
На CPU (ноутбук):
- 7B модель: 0.5-2 TPS
- Очень медленно

На GPU (24GB VRAM):
- 7B модель: 20-50 TPS (рекомендуется)
- 13B модель: 10-30 TPS
- 70B модель: 2-8 TPS

На высокопроизводительном сервере:
- 7B: 100-300 TPS
- 13B: 50-150 TPS
- 70B: 20-60 TPS

Cloud API (OpenAI):
- GPT-4: 100-200 TPS (примерно)
- GPT-3.5: 200-300 TPS
```

## Влияние на UX

```text
1 TPS: Очень медленно
└─ 1 слово в секунду

5 TPS: Заметна задержка
└─ 15 слов в секунду

10 TPS: Приемлемо для чата
└─ 30 слов в секунду

20+ TPS: Хорошо, почти в реальном времени
└─ 60+ слов в секунду

50+ TPS: Отлично
└─ 150+ слов в секунду
```

## Измерение TPS

```python
import time
from transformers import AutoModelForCausalLM, AutoTokenizer

model = AutoModelForCausalLM.from_pretrained("gpt2")
tokenizer = AutoTokenizer.from_pretrained("gpt2")

prompt = "The meaning of life is"
input_ids = tokenizer.encode(prompt, return_tensors="pt")

# Засечь время
start = time.time()

# Генерировать 100 токенов
output_ids = model.generate(
    input_ids,
    max_length=input_ids.shape[1] + 100,
    do_sample=True,
)

elapsed = time.time() - start

# Вычислить TPS
num_tokens = output_ids.shape[1] - input_ids.shape[1]  # сгенерировано
tps = num_tokens / elapsed

print(f"Generated {num_tokens} tokens in {elapsed:.2f} seconds")
print(f"TPS: {tps:.2f}")
```

## Факторы, влияющие на TPS

### Модель

```text
Размер модели ↑ → TPS ↓
- 7B: быстрее
- 70B: медленнее

Архитектура:
- SwiGLU: медленнее
- ReLU: быстрее
```

### Оборудование

```text
GPU:
- RTX 4090: 100+ TPS (высокопроизводительный)
- RTX 4080: 50-80 TPS
- A100: 200+ TPS
- CPU: 1-5 TPS
```

### Параметры генерации

```text
max_length ↑ → общее время ↑
temperature: не сильно влияет
top_p: может замедлить поиск

КВ сложность:
O(n²) для seq_len
Более длинные последовательности → медленнее
```

### Батчинг

```text
Батч размер 1: X TPS
Батч размер 4: ~2-3X TPS
Батч размер 8: ~3-4X TPS
```

## Оптимизация TPS

```text
1. KV Cache
   Включить автоматически в большинстве фреймворков
   Влияние: +500% ускорение

2. Quantization
   int4: +500-1000% ускорение
   int8: +300-500% ускорение
   
3. vLLM
   Continuous batching
   Влияние: +200-300% в батче

4. Compilation (torch.compile)
   Влияние: +10-20% ускорение

5. Speculative Decoding
   Влияние: +200-300% (зависит от модели)
```

## Практические рекомендации

```text
Для вашего приложения нужен TPS?

Chat приложение:
→ 5-10 TPS достаточно

Batch обработка (ночью):
→ 1+ TPS достаточно

Real-time анализ:
→ 20+ TPS нужно

Заменить OpenAI API:
→ 50+ TPS нужно
```

## Ресурсы

[vLLM Performance](https://docs.vllm.ai)
