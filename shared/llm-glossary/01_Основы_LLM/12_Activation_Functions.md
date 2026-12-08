# Activation Functions (Функции активации)

## Определение

Activation Functions — это функции, применяемые к выходам нейронов для введения нелинейности в модель.

## Популярные функции активации

### ReLU (Rectified Linear Unit)

```text
Формула: f(x) = max(0, x)

Графически:
- Если x < 0 → 0
- Если x ≥ 0 → x

Пример:
f(-2) = 0
f(0) = 0
f(3) = 3

Преимущества:
✓ Простая и быстрая
✓ Хорошо работает на практике
✓ Решает проблему исчезающего градиента

Недостатки:
✗ "Dead ReLU" проблема (нейроны становятся неактивными)
```

### GELU (Gaussian Error Linear Unit)

```text
Используется в BERT, GPT и других моделях

Формула (приближённая):
f(x) = 0.5 * x * (1 + tanh(sqrt(2/π) * (x + 0.044715 * x³)))

Характеристики:
- Гладкая функция
- Лучше чем ReLU
- Немного медленнее вычисляется
```

### SwiGLU

```text
Используется в более новых моделях (Llama, PaLM)

Формула:
SwiGLU(x, W, V, W2) = (Swish(xW) ⊗ xV)W2
где Swish(x) = x * sigmoid(x)
⊗ - поэлементное умножение

Преимущества:
✓ Лучше качество
✓ Увеличивает ёмкость модели
✗ Медленнее вычисляется
```

### Sigmoid

```text
Формула: f(x) = 1 / (1 + e^(-x))

Характеристики:
- Выход: (0, 1)
- S-образная кривая
- Используется редко в современных моделях
```

### Tanh

```text
Формула: f(x) = (e^x - e^(-x)) / (e^x + e^(-x))

Характеристики:
- Выход: (-1, 1)
- Похожа на Sigmoid но смещена
```

## Реализение

```python
import torch
import torch.nn.functional as F

# ReLU
x = torch.tensor([-2.0, 0.0, 3.0])
print(F.relu(x))  # tensor([0., 0., 3.])

# GELU
print(F.gelu(x))  # tensor([-0.3456, 0.0000, 2.9959])

# SiLU/Swish
print(F.silu(x))  # tensor([-0.2383, 0.0000, 2.8577])

# Собственная имплементация
class SwiGLU(torch.nn.Module):
    def forward(self, x):
        x, gate = x.chunk(2, dim=-1)
        return x * F.silu(gate)
```

## Выбор функции активации

```text
Современная практика:
- Feed-Forward layers: SwiGLU или GELU
- Hidden layers: ReLU (устаревает)
- Output layers: Softmax (для классификации)

Рекомендации:
✓ SwiGLU лучше для большых моделей
✓ GELU хороша для BERT-like моделей
✓ ReLU быстрее но качество хуже
```

## Ресурсы

[Gaussian Error Linear Units (GELUs)](https://arxiv.org/abs/1606.08415)
