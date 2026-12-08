# Dense Passage Retrieval (DPR)

## Определение

Dense Passage Retrieval — это метод поиска, использующий плотные (dense) эмбеддинги для найти релевантные документы без полнотекстового индекса.

## Как это работает

```text
Процесс:
1. Query: "Что такое LLM?" → embeddings → [0.1, 0.2, ..., 0.8]
2. Documents: "LLM это..." → embeddings → [0.1, 0.15, ..., 0.79]
3. Similarity: косинусное сходство между embeddings
4. Ранжирование: документы с высоким сходством вверху

Отличие от BM25:
- BM25: точное совпадение слов
- DPR: семантическое сходство (может быть нет точного совпадения)

Пример:
Query: "Автомобиль"
BM25 найдёт: "автомобиль", "авто", "машина"
DPR найдёт: "машина", "транспорт", "BMW", "автомобиль"
```

## Архитектура

```text
Query Encoder
    ↓
Query embeddings

Document Encoder
    ↓
Document embeddings

    ↓ Similarity computation
    
    ↓ Ranking
    
Top-k documents
```

## Реализация

```python
from transformers import AutoTokenizer, AutoModel
import torch
from sklearn.metrics.pairwise import cosine_similarity

# Модели
query_tokenizer = AutoTokenizer.from_pretrained("facebook/dpr-question_encoder-single-nq-base")
query_model = AutoModel.from_pretrained("facebook/dpr-question_encoder-single-nq-base")

doc_tokenizer = AutoTokenizer.from_pretrained("facebook/dpr-ctx_encoder-single-nq-base")
doc_model = AutoModel.from_pretrained("facebook/dpr-ctx_encoder-single-nq-base")

# Функция для получения embeddings
def get_embeddings(texts, tokenizer, model):
    inputs = tokenizer(texts, return_tensors="pt", padding=True, truncation=True)
    with torch.no_grad():
        outputs = model(**inputs)
    return outputs.pooler_output.numpy()

# Заранее закодировать документы
documents = [
    "LLM это большая языковая модель",
    "GPT-4 является языковой моделью",
    "Трансформер архитектура для NLP"
]

doc_embeddings = get_embeddings(documents, doc_tokenizer, doc_model)

# Query
query = "Что такое LLM?"
query_embedding = get_embeddings([query], query_tokenizer, query_model)

# Поиск
similarities = cosine_similarity(query_embedding, doc_embeddings)[0]
top_indices = similarities.argsort()[::-1][:3]

print("Top results:")
for idx in top_indices:
    print(f"- {documents[idx]}: {similarities[idx]:.3f}")
```

## Улучшение DPR

### In-batch negatives

```text
Во время обучения:
- Positive pair: (query, relevant_doc)
- Negative pair: (query, non_relevant_doc)

In-batch optimization:
- Для каждого query в батче
- Используйте другие документы как negatives
- Экономит память

Результат: лучше обучение
```

### Hard negatives

```text
Обычные negatives: случайные документы
Hard negatives: документы с высоким score но неправильные

Пример:
Query: "Что такое LLM?"
Hard negative: "Что такое SVM?" (похожий вопрос, но другая тема)

Результат: Модель учится различать подобные случаи
```

## DPR vs BM25

```text
DPR:
✓ Понимает семантику
✓ Хорошо для парафраз
✓ Может найти неочевидные связи
✗ Медленнее (нужна векторная БД)
✗ Требует GPU для кодирования

BM25:
✓ Быстро (полнотекстовый поиск)
✓ Хорошо для точных совпадений
✓ Работает на CPU
✗ Не понимает семантику
✗ Плохо для парафраз
```

## Hybrid Search

```text
Объединить DPR и BM25:

Query
  ├─ DPR поиск (semantic)
  │   ↓ Top 100 from dense index
  │
  ├─ BM25 поиск (lexical)
  │   ↓ Top 100 from BM25 index
  │
  └─ Объединить + Ранжировать
      ↓
      Top 10 результатов

Результат: лучшее от обоих методов!
```

## Ресурсы

[Dense Passage Retrieval](https://github.com/facebookresearch/DPR)
