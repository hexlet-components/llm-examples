# pgvector (векторный поиск в PostgreSQL)

## Определение

pgvector — расширение для PostgreSQL, добавляющее тип `vector` и операторы векторного сходства. Позволяет хранить embeddings и искать по ним, не выводя данные из реляционной БД. Де-факто стандарт «векторного поиска в существующей SQL-базе».

## Типы данных

```text
vector(dim)      float32, dim до 16 000        — основной тип
halfvec(dim)     float16, dim до 65 535        — 2 байта, экономия памяти (SQ-аналог)
bit(dim)         бинарный, Hamming distance    — для binary quantization
sparsevec        разреженный вектор            — для SPLADE/BGE-M3 sparse
```

## Операторы сходства

```text
<->     L2 / Euclidean distance
<#>     negative inner product  (для нормализованных == -cosine)
<=>     cosine distance
~>      Jaccard / Hamming (для bit)
```

Меньше значение — ближе. Для cosine обычно хранят нормализованные векторы и используют `<=>` или `<#>`.

## Индексы

```text
HNSW        графовый, де-факто стандарт, хорошо при произвольных запросах
IVFFlat     кластерный, меньше памяти на индекс, требует обучения
(без индекса — точный brute-force, нормально для <100k векторов)
```

Индекс строится под конкретную метрику (`vector_cosine_ops`, `vector_ip_ops`, `vector_l2_ops`) — сменить метрику → перестроить индекс.

## Реализация

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE docs (
    id     bigint PRIMARY KEY,
    text   text,
    embedding vector(1536)
);

-- индекс (cosine)
CREATE INDEX ON docs USING hnsw (embedding vector_cosine_ops);

-- запрос: 5 ближайших по смыслу
SELECT id, text, embedding <=> '[0.1, 0.2, ...]'::vector AS dist
FROM docs
ORDER BY embedding <=> '[0.1, 0.2, ...]'::vector
LIMIT 5;
```

```python
import psycopg
conn = psycopg.connect("dbname=mydb")
cur = conn.cursor()
cur.execute(
    "SELECT id, text, embedding <=> %s::vector AS dist "
    "FROM docs ORDER BY embedding <=> %s::vector LIMIT 5",
    (query_emb_str, query_emb_str),
)
```

## Когда выбирать pgvector

```text
+ Уже работаете на PostgreSQL — не нужна новая инфраструктура
+ JOIN embeddings с реляционными данными + фильтры (metadata filtering)
+ Транзакционность, бэкапы, права доступа «из коробки»
+ Хороший выбор для RAG на проектах модуля 2 (pgvector + embeddings)
− На очень больших масштабах (100M+) уступает специализированным векторным БД
```

## Схожие решения (векторный поиск в существующих/других БД)

| Решение | Где живёт | Особенность |
| --- | --- | --- |
| **pgvector** | PostgreSQL (extension) | самый популярный SQL-плагин |
| **pgvecto.rs** | PostgreSQL (Rust-extension) | форк pgvector, быстрее, больше метрик |
| **Elasticsearch / OpenSearch** | поисковые движки | тип `dense_vector`, HNSW, гибрид с BM25 |
| **Redis (RediSearch / vector)** | key-value | in-memory, быстро, для кэша/realtime |
| **MongoDB Atlas Vector Search** | документная БД | `$vectorSearch`, интеграция с документами |
| **ClickHouse** | колоночная аналитика | `Array` + функции distance, для аналитики на векторах |
| **sqlite-vec / sqlite-vss** | SQLite | встраиваемый, локальный/edge |
| **LanceDB** | columnar (Lance) | встраиваемая, для AI/мультимодал |
| **Vespa** | поисковая платформа | large-scale, гибрид + ranking-пайплайны |
| **Qdrant / Weaviate / Milvus / Pinecone** | специализированные векторные БД | максимально оптимизированы под vectors |

## Связанные термины

- Vector Database — специализированные СУБД для векторов
- ANN — HNSW/IVFFlat внутри pgvector
- Similarity Metrics — операторы сходства
- Vector Normalization — для корректного `<#>`/cosine
- Hybrid Search — pgvector + полнотекстовый (tsvector) внутри одного Postgres

## Ресурсы

[pgvector (GitHub)](https://github.com/pgvector/pgvector)
