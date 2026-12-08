# Vector Normalization (Нормализация вектора)

## Определение

Приведение вектора к единичной длине (L2-норме): после нормализации вектор лежит на единичной сфере.

## Формула

```text
||x||  = sqrt( сумма x_i^2 )
x̂      = x / ||x||        →  ||x̂|| = 1
```

## Зачем нужно

- Cosine similarity становится равен dot product → сравнение быстрее (одно умножение+сумма вместо нормировки каждый раз).
- Сравнение стабильно: не зависит от длины исходного текста.
- Все векторы — на единичной сфере, расстояния сопоставимы.

## Когда обязательно / когда нет

```text
OpenAI embeddings:        уже нормализованы — повторно не нужно
BGE / E5:                 см. доку модели; encode(normalize_embeddings=True)
Свой пуллинг из BERT:     обычно ТРЕБУЕТ нормализации
```

## Реализация

```python
import numpy as np
from sklearn.preprocessing import normalize

v = np.array([3.0, 4.0])
v_norm = v / np.linalg.norm(v)        # [0.6, 0.8]

# для батча
X = normalize(X, norm='l2')
```

## В pgvector и других

- pgvector: оператор `<=>` (cosine) учитывает норму; `<#>` (negative dot product) предполагает нормализованные вектора.
- Многие ANN-индексы (HNSW с метрикой InnerProduct) корректны только для нормализованных векторов.

## Связанные термины

- Similarity Metrics — связь cosine и dot product
- Embedding — что нормализуем
- pgvector — примеры операторов

## Ресурсы

[sklearn.preprocessing.normalize](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.normalize.html)
