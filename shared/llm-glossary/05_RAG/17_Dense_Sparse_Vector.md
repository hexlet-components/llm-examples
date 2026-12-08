# Dense vs Sparse Vector (Плотный и разреженный вектор)

## Определение

- **Dense vector** — почти все компоненты ненулевые (это и есть embeddings).
- **Sparse vector** — большинство компонент нули, хранится как `{индекс: значение}` (TF-IDF, BM25, SPLADE).

## Сравнение

```text
Dense:   [0.21, -0.43, 0.88, ..., 0.12]      dim ~ 384..3072, все позиции заполнены
Sparse:  {12: 1.4, 89: 0.7, 4021: 2.1}       dim ~ десятки тысяч, ненулевых мало
```

| Признак | Dense | Sparse |
| --- | --- | --- |
| Что кодирует | смысл (семантика) | наличие терминов (лексика) |
| Откуда берётся | нейросеть (embedding-модель) | TF-IDF / BM25 / SPLADE |
| Тип поиска | Semantic Search | Lexical (BM25) |
| Память на вектор | больше | меньше (только ненулевые) |
| Поиск точных строк/артикулов | слабо | хорошо |

## В RAG

Гибридный поиск (Hybrid Search) объединяет оба сигнала: dense ловит смысл, sparse — точные термины, имена, артикулы, редкие слова. Современные sparse-векторы (SPLADE, BGE-M3 sparse) тоже нейросетевые, но разреженные.

## Реализация (sparse)

```python
from sklearn.feature_extraction.text import TfidfVectorizer
vec = TfidfVectorizer()
X = vec.fit_transform(documents)   # sparse matrix
```

## Связанные термины

- Embedding — плотное представление
- Hybrid Search — совместное использование dense + sparse
- BM25 — классический sparse-ранкинг
- Similarity Metrics — метрики для dense

## Ресурсы

[SPLADE (sparse neural retrievers)](https://github.com/naver/splade)
