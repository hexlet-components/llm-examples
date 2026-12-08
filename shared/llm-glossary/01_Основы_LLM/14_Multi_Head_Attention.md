# Multi-Head Attention (Многоголовое внимание)

## Определение

Multi-Head Attention — это механизм внимания, который применяется несколько раз параллельно с разными проекциями, позволяя модели обращать внимание на разные аспекты.

## Как это работает

```text
Single-Head Attention:
Query (Q) @ Key (K)^T → Weights → Value (V)
Выход: [особенности]

Multi-Head Attention:
Head 1: Q1 @ K1^T → Weights1 → V1 → [особенности_1]
Head 2: Q2 @ K2^T → Weights2 → V2 → [особенности_2]
Head 3: Q3 @ K3^T → Weights3 → V3 → [особенности_3]
...
Head N: QN @ KN^T → WeightsN → VN → [особенности_N]

Все объединяются в одно представление
```

## Преимущества

```text
✓ Разные heads могут учитывать разные отношения
  Head 1: Синтаксические отношения
  Head 2: Семантические отношения
  Head 3: Длинные зависимости
  
✓ Более гибкое внимание
✓ Лучше обобщает

✗ Больше параметров
✗ Медленнее вычисляется
```

## Формула

```text
MultiHead(Q, K, V) = Concat(head_1, ..., head_h) W^O

где:

head_i = Attention(Q W_i^Q, K W_i^K, V W_i^V)

Attention(Q, K, V) = softmax(Q K^T / sqrt(d_k)) V
```

## Реализация

```python
import torch
import torch.nn as nn

class MultiHeadAttention(nn.Module):
    def __init__(self, d_model=512, num_heads=8):
        super().__init__()
        self.num_heads = num_heads
        self.d_model = d_model
        self.d_k = d_model // num_heads
        
        self.W_q = nn.Linear(d_model, d_model)
        self.W_k = nn.Linear(d_model, d_model)
        self.W_v = nn.Linear(d_model, d_model)
        self.W_o = nn.Linear(d_model, d_model)
    
    def forward(self, Q, K, V, mask=None):
        batch_size = Q.size(0)
        
        # Применить линейные преобразования и split на heads
        Q = self.W_q(Q).view(batch_size, -1, self.num_heads, self.d_k).transpose(1, 2)
        K = self.W_k(K).view(batch_size, -1, self.num_heads, self.d_k).transpose(1, 2)
        V = self.W_v(V).view(batch_size, -1, self.num_heads, self.d_k).transpose(1, 2)
        
        # Attention
        scores = torch.matmul(Q, K.transpose(-2, -1)) / math.sqrt(self.d_k)
        if mask is not None:
            scores = scores.masked_fill(mask == 0, -1e9)
        
        attention_weights = torch.softmax(scores, dim=-1)
        context = torch.matmul(attention_weights, V)
        
        # Объединить heads
        context = context.transpose(1, 2).contiguous()
        context = context.view(batch_size, -1, self.d_model)
        
        # Финальное линейное преобразование
        output = self.W_o(context)
        
        return output
```

## Количество heads

```text
Популярные выборы:
- GPT-2: 12 heads
- BERT: 12 heads
- GPT-3: 96 heads
- Llama: 32 heads

Правило: num_heads должен делить d_model нацело
d_k = d_model / num_heads

Обычно: d_k = 64
```

## Анализ heads

```text
Каждый head может учитывать разные типы отношений:

HEAD 1: Правила согласования
"The cat was" → внимание на глаголы

HEAD 2: Синтаксис
Правила построения предложения

HEAD 3: Коэффиценты
Слова, которые часто встречаются вместе

HEAD 4: Дальние зависимости
Кореференция (he = John)
```

## Ресурсы

[Attention is All You Need](https://arxiv.org/abs/1706.03762)
