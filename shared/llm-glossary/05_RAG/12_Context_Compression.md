# Context Compression (Сжатие контекста)

## Определение

Context Compression — это техника сжатия найденного контекста перед передачей в LLM для уменьшения использования токенов и улучшения скорости обработки.

## Методы сжатия

```text
1. Summarization
   Найденные документы -> Краткое резюме
   Результат: Ключевая информация в меньше токенов

2. Selection
   Выбрать только релевантные части
   Убрать лишний текст

3. Filtering
   Удалить документы, которые не помогают
   Оставить только самые релевантные

4. Reranking + Selection
   Переранжировать -> Выбрать top-K -> Сжать
```

## Пример

```text
Оригинальный контекст:
"Кошка - домашнее млекопитающее. Они живут долго.
 Кошки любят спать. Они едят мясо. Черные кошки...
 [200 больше текста]"
20 документов × 500 токенов = 10,000 токенов

После сжатия:
"Кошки - домашние млекопитающие, которые едят мясо
 и любят спать. Живут долго."
Итого: 100 токенов (в 100 раз меньше!)
```

## Реализация с Langchain

```python
from langchain.retrievers import ContextualCompressionRetriever
from langchain.retrievers.document_compressors import LLMChainExtractor
from langchain.llms import OpenAI

llm = OpenAI()

# Создать compressor
compressor = LLMChainExtractor.from_llm(llm)

# Создать compressed retriever
compression_retriever = ContextualCompressionRetriever(
    base_compressor=compressor,
    base_retriever=retriever
)

# Использование
docs = compression_retriever.get_relevant_documents(query)
```

## Преимущества

```text
✓ Меньше токенов
✓ Быстрее обработка
✓ Дешевле API запросы
✓ Более фокусированные ответы
```

## Недостатки

```text
✗ Дополнительный проход через LLM
✗ Может потерять некоторую информацию
✗ Медленнее для простых запросов
```

## Когда использовать

```text
Используйте если:
✓ Много документов найдено
✓ Большой контекст используется
✓ Нужно оптимизировать затраты

Не нужна если:
✗ Уже мало токенов
✗ Все документы одинаково релевантны
```

## Ресурсы

[LangChain Context Compression](https://python.langchain.com)
