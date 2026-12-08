# Positional Embeddings (Позиционные эмбеддинги)

## Определение

Positional Embeddings — это метод кодирования позиций токенов в последовательности для сохранения информации о порядке слов.

## Почему нужны?

```text
Проблема:
Трансформер использует Self-Attention
Attention не знает порядок слов (полностью параллелен)

Пример:
"Кот ловит мышь" → embeddings → Attention
"Мышь ловит кота" → embeddings → Attention
Attention видит те же token embeddings!

Решение:
Добавить информацию о позиции каждого токена
```

## Виды позиционных эмбеддингов

### Absolute Positional Embeddings

```text
pos_emb = embedding_table[position]

Пример:
Position 0: [0.1, 0.2, 0.3, ...]
Position 1: [0.4, 0.5, 0.6, ...]
Position 2: [0.7, 0.8, 0.9, ...]

Итоговое embedding = token_emb + pos_emb
```

### Rotary Position Embeddings (RoPE)

```text
Метод, применяемый Query и Key
Вращает embeddings на угол, зависящий от позиции

Преимущества:
- Хорошо работает для больших context windows
- Используется в Llama, Qwen, других моделей
```

### Alibi (Attention with Linear Biases)

```text
Добавляет смещение, зависящее от расстояния между позициями
Не требует явных embeddings

Используется в:
- BLOOM
- MPT
```

## Реализация

```python
import torch
import math

def get_positional_embeddings(seq_length, d_model):
    """Абсолютные позиционные эмбеддинги (из Transformer статьи)"""
    position = torch.arange(seq_length).unsqueeze(1)  # [seq_len, 1]
    div_term = torch.exp(torch.arange(0, d_model, 2) * -(math.log(10000.0) / d_model))
    
    pe = torch.zeros(seq_length, d_model)
    pe[:, 0::2] = torch.sin(position * div_term)
    pe[:, 1::2] = torch.cos(position * div_term)
    
    return pe

# Использование
pos_emb = get_positional_embeddings(seq_length=512, d_model=768)
# token_emb + pos_emb
```

## Формула

$$PE_{(pos,2i)} = \sin\left(\frac{pos}{10000^{2i/d_{model}}}\right)$$

$$PE_{(pos,2i+1)} = \cos\left(\frac{pos}{10000^{2i/d_{model}}}\right)$$

## Особенности

```text
✓ Позволяет модели понимать порядок
✓ Экономит параметры
✓ Переиспользуются для разных длин последовательностей

✗ Может быть неправильна для очень длинных текстов
✗ Разные методы дают разные результаты
```

## Ресурсы

[Attention is All You Need](https://arxiv.org/abs/1706.03762)
