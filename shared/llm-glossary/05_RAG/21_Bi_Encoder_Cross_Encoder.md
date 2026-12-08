# Bi-encoder vs Cross-encoder (Двухкодировщик и кросс-кодировщик)

## Определение

Две архитектуры ранжирования текстовых пар (запрос–документ), определяющие весь конвейер современного retrieval:

- **Bi-encoder** — отдельно кодирует запрос и документ в embeddings; сходство — dot/cosine. Быстрый, масштабируемый, но менее точный.
- **Cross-encoder** — кодирует пару `[запрос; документ]` вместе через attention; на выходе одна оценка релевантности. Точный, но дорогой.

## Сравнение

```text
Bi-encoder:
  query  → [emb] ┐
                  ├─ dot/cosine → score
  doc    → [emb] ┘
  Документы можно предпосчитать и проиндексировать → поиск за миллисекунды

Cross-encoder:
  [query ⊕ doc] → transformer → score
  Каждую пару надо прогнать заново → нельзя предпосчитать
```

| Признак | Bi-encoder | Cross-encoder |
| --- | --- | --- |
| Скорость | очень быстро (поиск) | медленно (прогон пары) |
| Масштаб | миллионы документов | десятки–сотни кандидатов |
| Точность | средняя–высокая | высокая |
| Хранение | embeddings в индексе | модель только |
| Роль в пайплайне | Retrieval (1-я стадия) | Reranking (2-я стадия) |

## Двухстадийный retrieval

```text
1. Bi-encoder (DPR / BGE / E5) → топ-100 кандидатов из миллиона
2. Cross-encoder (bge-reranker, Cohere Rerank) → переранжировать топ-100 → топ-10
```

## Реализация

```python
from sentence_transformers import SentenceTransformer, CrossEncoder

# Bi-encoder: retrieval
bi = SentenceTransformer('BAAI/bge-m3')
doc_embs = bi.encode(docs, normalize_embeddings=True)
q = bi.encode([query], normalize_embeddings=True)[0]
candidates = (doc_embs @ q).argsort()[::-1][:50]

# Cross-encoder: rerank
ce = CrossEncoder('BAAI/bge-reranker-v2-m3')
pairs = [(query, docs[i]) for i in candidates]
scores = ce.predict(pairs)
reranked = [candidates[i] for i in scores.argsort()[::-1][:10]]
```

## Связанные термины

- Dense Passage Retrieval — пример bi-encoder
- Reranking — где живёт cross-encoder
- Embedding Model — основа bi-encoder
- Hybrid Search — ещё один способ улучшить первую стадию

## Ресурсы

[Sentence-Transformers: Cross-Encoders](https://www.sbert.net/docs/cross_encoder/usage/usage.html)
