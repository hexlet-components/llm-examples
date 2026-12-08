# ANN (Approximate Nearest Neighbor / Приближённый поиск ближайших соседей)

## Определение

ANN — семейство алгоритмов поиска векторов, ближайших к запросу, с допуском: вместо точного перебора всех векторов (KNN) строится индекс, который отдаёт результат за миллисекунды на миллионах записей, ценой небольшой потери точности (recall).

## Зачем

```text
Точный KNN:       сравнить запрос со ВСЕМИ векторами → O(N)
                  на 1M+ векторов — слишком медленно
ANN:              структура индекса отсекает почти всё пространство
                  recall ~95–99% при скорости в сотни раз выше
```

## Основные подходы и индексы

### HNSW (Hierarchical Navigable Small World)

Граф: векторы — узлы, рёбра — к «соседям». Многослойный граф позволяет быстро спуститься к окрестности запроса. Де-факто стандарт в современных векторных БД (pgvector, Qdrant, Milvus, Weaviate). Параметры: `m` (связность), `ef_construction` / `ef_search` (глубина).

### IVF (Inverted File)

Кластеризация (k-means): векторы разбиваются на `nlist` кластеров; при поборе проверяются только `nprobe` ближайших кластеров. Хорош для очень больших наборов.

### IVFPQ

IVF + Product Quantization: векторы сжимаются (PQ) → огромная экономия памяти. Точность ниже, масштаб — больше.

### FAISS

Библиотека от Facebook/Meta, реализующая IVF, IVFPQ, HNSW, точный brute-force. Не СУБД — движок/индекс.

### Другие

```text
ScaNN (Google), DiskANN (Microsoft, дисковые индексы),
Graph-based: NGT, Vamana
```

## Реализация (FAISS)

```python
import faiss, numpy as np

dim = 384
index = faiss.IndexHNSWFlat(dim, 32)        # HNSW, M=32
index.add(vectors.astype('float32'))        # N x dim

D, I = index.search(query.astype('float32'), k=5)   # топ-5
```

## Компромисс

```text
Точнее:    ↑ ef_search / nprobe, без квантования   → медленнее, больше памяти
Быстрее:   ↓ ef_search / nprobe, с квантованием     → ниже recall
```

Цель: подобрать параметры так, чтобы recall ~0.95+ при нужной задержке.

## Связанные термины

- Vector Database — СУБД, в которых живут ANN-индексы
- Similarity Metrics — метрика, по которой ищут соседей
- Vector Quantization — сжатие векторов внутри индекса
- pgvector — HNSW/IVFFlat для PostgreSQL

## Ресурсы

[FAISS wiki](https://github.com/facebookresearch/faiss/wiki)
