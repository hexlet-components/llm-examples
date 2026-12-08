# Reranking (Переранжирование)

## Определение

Reranking — это техника переупорядочивания результатов поиска с использованием более точной модели для улучшения релевантности.

## Как это работает

```text
Стандартный поиск:
1. Vector search с быстрым алгоритмом
   Результаты: 100 документов

2. Проблема: Первые результаты не всегда лучшие

Reranking подход:
1. Vector search с быстрым алгоритмом
   Результаты: 100 документов

2. Переранжирование с точной моделью
   Используем более сложную модель для переупорядочивания

3. Вернуть топ К результатов
   Обычно top 10-20
```

## Архитектура

```text
Запрос
  ↓
Dense Retriever (быстрый)
  ↓
Top 100 документов
  ↓
Reranker (точный)
  ↓
Top 10 документов ← Лучше качество!
```

## Примеры использования

```python
from qdrant_client import QdrantClient
from sentence_transformers import CrossEncoder

# Инициализация
qdrant = QdrantClient()
reranker = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-12-v2')

# Поиск
results = qdrant.search(
    collection_name="docs",
    query_vector=query_vector,
    limit=100  # Получить много результатов
)

# Переранжирование
docs = [r.payload["text"] for r in results]
pairs = [[query, doc] for doc in docs]
scores = reranker.predict(pairs)

# Сортировка по новым scores
reranked = sorted(zip(results, scores), key=lambda x: x[1], reverse=True)
top_10 = [r[0] for r in reranked[:10]]
```

## Модели для Reranking

```text
MS MARCO
- Обучена на запросах и документах
- Хорошо для general search

Cross-encoder/ms-marco-TinyBERT-L-2
- Маленькая, быстрая

Cross-encoder/qnli-distilroberta-base
- Для QA задач

Cohere Rerank
- Cloud API
- Специализирована для reranking
```

## Преимущества

```text
✓ Лучшие результаты
  Precision значительно улучшается

✓ Оптимизация затрат
  Переранживаем только top-N

✓ Гибкость
  Можно использовать разные модели

✓ Контроль качества
  Легко заменить reranker
```

## Недостатки

```text
✗ Медленнее (дополнительный проход)
✗ Требует больше вычислений
✗ Может переупорядочить
```

## Ресурсы

[Cohere Rerank](https://docs.cohere.com/docs/rerank)
