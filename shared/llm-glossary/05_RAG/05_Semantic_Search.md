# Semantic Search (Семантический поиск)

## Определение

Semantic Search — это поиск, основанный на значении (смысле) текста, а не на точном совпадении ключевых слов.

## Как это работает

```text
Традиционный поиск:
Query: "как готовить макароны"
Результаты: Только документы с этими словами
Проблема: Может пропустить "рецепты пасты"

Семантический поиск:
Query: "как готовить макароны"
        ↓ (embeddings)
Vector: [0.234, -0.123, ..., 0.856]

Search в vector DB по смыслу:
- "рецепты пасты" - похожий смысл ✓
- "как варить спагетти" - похожий смысл ✓
- "история макаронных изделий" - не похожа ✗
```

## Преимущества

```text
✓ Понимает синонимы и варианты
✓ Находит релевантную информацию
✓ Работает на разных языках
✓ Понимает контекст
```

## Примеры использования

```text
Search engine:
- Google поиск с семантикой
- Более релевантные результаты

Документооборот:
- Найти похожие контракты
- Классифицировать документы

Customer support:
- Найти похожие вопросы
- Быстро найти решение

Рекомендации:
- Рекомендовать похожие товары
- Персонализировать контент
```

## Реализация

```python
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

# Модель для embeddings
model = SentenceTransformer('sentence-transformers/paraphrase-MiniLM-L6-v2')

# Создание vector DB
client = QdrantClient()

# Индексирование
embeddings = model.encode(documents)
for idx, emb in enumerate(embeddings):
    client.upsert(
        collection_name="documents",
        points=[(idx, emb, {"text": documents[idx]})]
    )

# Поиск
query_embedding = model.encode("как готовить макароны")
results = client.search(
    collection_name="documents",
    query_vector=query_embedding,
    limit=5
)
```

## Ресурсы

[Qdrant](https://qdrant.tech)
