# MMR (Maximal Marginal Relevance / Максимальная маржинальная релевантность)

## Определение

Алгоритм отбора документов, который балансирует между **релевантностью** запросу и **разнообразием** среди отобранных. Жадерно добавляет документ, который одновременно близок к запросу и далёк от уже выбранных.

## Зачем

Обычный топ-K поиска часто возвращает почти дубликаты (один и тот же смысл в 5 перефразированиях). MMR разбавляет выдачу, чтобы контекст для LLM был шире и без повторов.

## Формула

```text
MMR = argmax  [  λ · sim(d, query)  −  (1−λ) · max_{d'∈S} sim(d, d')  ]
             d∉S

λ = 1:   чистая релевантность (обычный топ-K)
λ = 0:   максимальное разнообразие (игнор запрос)
типично: λ = 0.5..0.7
```

## Пример

```text
Запрос: "как настроить CI/CD"
Топ-K (без MMR):  3 почти одинаковых статьи про GitHub Actions
С MMR:            GitHub Actions + GitLab CI + общий гайд по пайплайнам
```

## Реализация

```python
import numpy as np

def mmr(query_emb, doc_embs, k=5, lambda_=0.7):
    selected, remaining = [], list(range(len(doc_embs)))
    sims_to_query = doc_embs @ query_emb
    while len(selected) < k and remaining:
        scores = []
        for i in remaining:
            rel = sims_to_query[i]
            diversity = max([doc_embs[i] @ doc_embs[j] for j in selected], default=0)
            scores.append(lambda_ * rel - (1 - lambda_) * diversity)
        best = remaining[int(np.argmax(scores))]
        selected.append(best)
        remaining.remove(best)
    return selected
```

## Где применяется

```text
RAG:                разнообразный контекст → меньше повторов в ответе LLM
Поисковые выдачи:    не показывать дубликаты
Саммари:            покрыть больше фактов
```

## Связанные термины

- Similarity Metrics — sim() внутри MMR
- Reranking — альтернативный путь улучшить выдачу
- Context Compression — другой способ ужать контекст
- Embedding — на чём считается разнообразие

## Ресурсы

[Original MMR paper (Carbonell & Goldstein, 1998)](https://www.cs.cmu.edu/~jgc/publication/The_Use_MMR_Diversity_Based_LTMIR_1998.pdf)
