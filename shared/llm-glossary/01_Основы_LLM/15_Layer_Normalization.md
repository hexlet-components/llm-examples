# Layer Normalization (Нормализация слоёв)

## Определение

Layer Normalization — это техника нормализации входов каждого слоя нейросети для стабилизации и ускорения обучения.

## Проблема

```text
Внутреннее ковариантное смещение (Internal Covariate Shift):
- Во время обучения распределение входов каждого слоя меняется
- Слой должен адаптироваться к новым распределениям
- Замедляет обучение

Пример:
Слой 1 выход: [0.1, 0.2, 0.3]
Слой 2 выход: [0.4, 0.5, 0.6]
Слой 3 выход: [10, 20, 30] ← совсем другая шкала!
```

## Как работает Layer Norm

```text
Для каждого примера независимо:

1. Вычислить среднее и стандартное отклонение по признакам
   μ = mean(x)
   σ = std(x)

2. Нормализовать
   x_norm = (x - μ) / (σ + ε)

3. Масштабировать и сдвигать
   y = γ * x_norm + β

γ и β — обучаемые параметры
```

## Формула

$$\text{LayerNorm}(x) = \gamma \frac{x - E[x]}{\sqrt{\text{Var}(x) + \epsilon}} + \beta$$

## Реализация

```python
import torch
import torch.nn as nn

class LayerNormalization(nn.Module):
    def __init__(self, d_model=512, epsilon=1e-6):
        super().__init__()
        self.d_model = d_model
        self.epsilon = epsilon
        
        # Обучаемые параметры
        self.gamma = nn.Parameter(torch.ones(d_model))
        self.beta = nn.Parameter(torch.zeros(d_model))
    
    def forward(self, x):
        # x shape: [batch, seq_len, d_model]
        
        # Вычислить среднее и дисперсию по последнему измерению
        mean = x.mean(dim=-1, keepdim=True)  # [batch, seq_len, 1]
        var = x.var(dim=-1, keepdim=True)    # [batch, seq_len, 1]
        
        # Нормализовать
        x_norm = (x - mean) / torch.sqrt(var + self.epsilon)
        
        # Масштабировать и сдвигать
        output = self.gamma * x_norm + self.beta
        
        return output

# Или встроенная версия PyTorch
layer_norm = nn.LayerNorm(d_model=512)
```

## Batch Norm vs Layer Norm

```text
Batch Normalization:
- Нормализует по батчу (между примерами)
- Зависит от размера батча
- Проблемы при малых батчах

Layer Normalization:
- Нормализует по признакам (внутри примера)
- Не зависит от батча
- Работает лучше в Трансформерах

Для LLM:
✓ Используется Layer Norm
✓ Не зависит от размера батча
```

## Применение в Трансформере

```text
Трансформер архитектура:
Input
  ↓
Layer Norm
  ↓
Multi-Head Attention
  ↓
Residual (x + attention)
  ↓
Layer Norm
  ↓
Feed-Forward
  ↓
Residual (x + ff)
  ↓
Output
```

## Pre-Norm vs Post-Norm

```text
Post-Norm (оригинальный Transformer):
x → attention → + → layer_norm → feed_forward → + → layer_norm

Pre-Norm (современный подход):
x → layer_norm → attention → + → layer_norm → feed_forward → +

Pre-Norm:
✓ Лучше для глубоких сетей
✓ Более стабилен
✓ Используется в GPT, Llama
```

## Ресурсы

[Layer Normalization](https://arxiv.org/abs/1607.06450)
