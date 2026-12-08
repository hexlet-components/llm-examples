# Embedding Model (Модель embeddings)

## Определение

Embedding model — модель, которая превращает текст (или иной объект) в embedding-вектор фиксированной размерности. Обучена так, чтобы близкие по смыслу тексты были близки в векторном пространстве — это её отличие от «голого» BERT, который дает векторы, но не оптимизированные под поиск.

## Популярные модели

```text
OpenAI:        text-embedding-3-small / large  (1536 / 3072)
Cohere:        embed-v3
BGE (BAAI):    bge-m3, bge-large — открытые, высокие места в MTEB
E5 / GTE:      открытые, доступны через sentence-transformers
Yandex:        YandexGPT Embeddings (через AI Studio / Foundation Models API)
```

## Как выбрать

```text
Размерность:    больше dim → точнее, но дороже хранение и поиск
Язык:           мультиязычная (bge-m3) vs моноязычная
Домен:          общая vs code/legal/medical
Деплой:         API (OpenAI/Cohere/Yandex) vs self-hosted (BGE/E5)
Рейтинг:        MTEB leaderboard — эталонный бенчмарк embeddings
```

## Реализация

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('BAAI/bge-m3')   # мультиязычная
docs = model.encode(documents, normalize_embeddings=True)
query = model.encode([q], normalize_embeddings=True)[0]
```

## Ловушки

- Нельзя смешивать embeddings от разных моделей в одном индексе — метрики бессмысленны.
- Модель для запроса и для документа — одна и та же (в случае bi-encoder).
- Размерность модели = размерность векторной БД; сменить модель → переиндексация.

## Связанные термины

- Embedding — что такое векторное представление
- Similarity Metrics — как сравнивать embeddings
- Bi-encoder vs Cross-encoder — роль embedding-модели в retrieval
- Vector Database — где хранятся embeddings

## Ресурсы

[MTEB Leaderboard](https://huggingface.co/spaces/mteb/leaderboard)
