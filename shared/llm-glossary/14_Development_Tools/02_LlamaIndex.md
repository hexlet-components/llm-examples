# LlamaIndex (RAG Framework)

## Определение

LlamaIndex (раньше GPT Index) — это фреймворк для индексирования и поиска по документам, оптимизированный для RAG приложений.

## Основные компоненты

```text
1. Data Loaders
   - PDF, Web pages, Database
   - Документы в структурированный вид

2. Node Parsers
   - Chunking стратегии
   - Разбиение на части

3. Embeddings
   - OpenAI, HuggingFace embeddings
   - Векторизация текста

4. Vector Store
   - Qdrant, Pinecone, FAISS
   - Хранение embeddings

5. Retrievers
   - BM25, Dense, Hybrid
   - Поиск релевантных документов

6. Query Engine
   - RAG pipeline
   - Интеграция retriever + LLM
```

## Архитектура

```text
Documents
    ↓
Node Parser (chunking)
    ↓
Embeddings Model
    ↓
Vector Store (Qdrant/Pinecone)
    ↓
Retriever (найти релевантное)
    ↓
Ranker (переранжировать)
    ↓
LLM (генерировать ответ)
    ↓
Response
```

## Использование

```python
from llama_index import SimpleDirectoryReader, GPTVectorStoreIndex

# Загрузить документы
documents = SimpleDirectoryReader('data').load_data()

# Создать индекс
index = GPTVectorStoreIndex.from_documents(documents)

# Запросить
query_engine = index.as_query_engine()
response = query_engine.query("Что такое LLM?")

print(response)
```

## Расширенный пример

```python
from llama_index import Document, ServiceContext, VectorStoreIndex
from llama_index.vector_stores import QdrantVectorStore
from llama_index.embeddings import OpenAIEmbedding
from llama_index.llms import OpenAI
from qdrant_client import QdrantClient

# Инициализация
client = QdrantClient()
vector_store = QdrantVectorStore(client)

service_context = ServiceContext.from_defaults(
    embed_model=OpenAIEmbedding(),
    llm=OpenAI(model="gpt-4"),
)

# Создать индекс
index = VectorStoreIndex.from_documents(
    documents,
    vector_store=vector_store,
    service_context=service_context
)

# Query
query_engine = index.as_query_engine(
    similarity_top_k=5,  # Вернуть топ 5
)

response = query_engine.query("Как работает RAG?")
```

## Query Types

```text
1. Simple Query Engine
   - Стандартный RAG
   - Retrieve + LLM

2. Router Query Engine
   - Выбрать метод на основе запроса
   - Query type classification

3. Sub Question Query Engine
   - Разбить запрос на подвопросы
   - Каждый запрос → поиск
   - Объединить результаты

4. SQL Query Engine
   - Прямой запрос к БД
   - Для структурированных данных
```

## Chunking стратегии

```python
from llama_index.node_parser import SimpleNodeParser

# Фиксированный размер
parser = SimpleNodeParser.from_defaults(
    chunk_size=1024,
    chunk_overlap=20,
)

# Семантический
from llama_index.node_parser import SemanticSplitter
parser = SemanticSplitter(
    buffer_size=1,
    breakpoint_percentile_threshold=95,
)

# Применить
nodes = parser.get_nodes_from_documents(documents)
```

## Сравнение с LangChain

```text
LangChain:
- Более общий фреймворк
- Больше интеграций
- Агенты встроены

LlamaIndex:
- Специализирован на RAG
- Лучше для документов
- Оптимизирован поиск
- Меньше абстракции
```

## Когда использовать

```text
Используйте LlamaIndex если:
✓ Строите RAG систему
✓ Много документов
✓ Нужна гибкость в поиске
✓ Интеграция с vector store

Используйте LangChain если:
✓ Нужны агенты
✓ Много интеграций
✓ Общее LLM приложение
```

## Ресурсы

[LlamaIndex Documentation](https://docs.llamaindex.ai)
