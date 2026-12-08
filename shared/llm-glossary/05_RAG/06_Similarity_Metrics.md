# Similarity Metrics (Метрики сходства векторов)

## Определение

Способы численно сравнить два embedding-вектора: насколько они «похожи». От выбора метрики зависит, какие векторы векторная БД сочтёт ближайшими соседями.

## Основные метрики

### Cosine Similarity (косинусное сходство)

```text
cos(a, b) = (a · b) / (||a|| · ||b||)        диапазон [-1, 1]
```

Сравнивает направления, игнорирует длину. Стандарт для текстовых embeddings: 1 = одинаковый смысл, 0 = независимы.

### Cosine Distance (косинусное расстояние)

```text
d = 1 - cos(a, b)        диапазон [0, 2]
```

«Расстояние» для векторной БД: меньше = ближе. Внимание: similarity и distance — разные числа, не путать.

### Dot Product (скалярное произведение)

```text
a · b = Σ a_i · b_i
```

Для нормализованных векторов `a · b == cos(a, b)`. Быстрее (нет деления на нормы) — поэтому индексы часто хранят нормализованные векторы и считают dot.

### Euclidean Distance / L2 (евклидово расстояние)

```text
d = sqrt( Σ (a_i - b_i)^2 )
```

Геометрическое расстояние. Для нормализованных векторов `L2^2 = 2·(1 - cosine)`, то есть ранжирование совпадает с cosine.

### Manhattan Distance / L1

```text
d = Σ |a_i - b_i|
```

Реже применяется для embeddings; устойчив к выбросам, но на плотных векторах проигрывает L2.

## Когда какую

```text
Текстовые embeddings (нормализованные):   cosine / dot  (равнозначны)
Геометрия, координаты, эмбеддинги без норм.:   euclidean (L2)
Нужна скорость в ANN-индексе:             dot на нормализованных
```

## Реализация

```python
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

a = np.array([[0.2, 0.5, -0.1]])
b = np.array([[0.1, 0.6,  0.2]])

cos = cosine_similarity(a, b)[0, 0]   # сходство
dot = float(a @ b.T)                  # для нормализованных == cos
l2   = float(np.linalg.norm(a - b))
```

## Ловушки

- similarity (больше = лучше) vs distance (меньше = лучше) — следите за знаком при порогах.
- Метрика поиска в БД должна совпадать с метрикой, на которой обучали/нормализовали embeddings.
- В pgvector: `<=>` cosine, `<#>` negative dot, `<->` L2.

## Связанные термины

- Vector Normalization — почему для нормализованных dot == cosine
- Embedding — что сравниваем
- ANN — быстрый поиск ближайших по метрике
- pgvector — операторы метрик

## Ресурсы

[sklearn cosine_similarity](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.pairwise.cosine_similarity.html)
