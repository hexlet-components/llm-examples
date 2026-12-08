# LangChain

## Определение

LangChain — это фреймворк для разработки приложений на базе LLM, предоставляющий инструменты для интеграции с моделями, памятью, базами данных и инструментами.

## Основные компоненты

```text
1. Models
   - LLM: Большие языковые модели
   - Chat Models: Модели для диалогов
   - Embedding Models: Модели для эмбеддингов

2. Prompts
   - Prompt Templates: Шаблоны промптов
   - Few-shot: Примеры в промпте

3. Memory
   - ConversationMemory: История диалога
   - VectorStoreMemory: Память с векторными БД
   - Summary Memory: Краткое резюме

4. Chains
   - Sequential Chain: Последовательность операций
   - Router Chain: Выбор цепи на основе условия
   - Custom Chain: Собственная цепь

5. Agents
   - Zero-shot Agent: Без примеров
   - ReAct Agent: Рассуждение + действие
   - Tools: Функции для агента

6. Tools
   - Google Search
   - Calculator
   - Wikipedia
   - Собственные инструменты

7. Retrievers
   - Vector Store Retriever
   - BM25 Retriever
   - Ensemble Retriever
```

## Архитектура

```text
User Input
    ↓
Prompt Template (добавить контекст)
    ↓
LLM Model (генерировать ответ)
    ↓
Output Parser (парсить результат)
    ↓
Memory (сохранить)
    ↓
User Output
```

## Пример использования

```python
from langchain.llms import OpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain

# Создать LLM
llm = OpenAI(temperature=0.7)

# Создать промпт
prompt = PromptTemplate(
    input_variables=["topic"],
    template="Напиши статью про {topic}"
)

# Создать цепь
chain = LLMChain(llm=llm, prompt=prompt)

# Использовать
result = chain.run(topic="LLM")
print(result)
```

## RAG с LangChain

```python
from langchain.vectorstores import FAISS
from langchain.embeddings.openai import OpenAIEmbeddings
from langchain.retrievers import ContextualCompressionRetriever
from langchain.retrievers.document_compressors import LLMChainExtractor

# Создать vectorstore
embeddings = OpenAIEmbeddings()
vectorstore = FAISS.load_local("db", embeddings)

# Создать retriever
retriever = vectorstore.as_retriever()

# Добавить compression
compressor = LLMChainExtractor.from_llm(llm)
compression_retriever = ContextualCompressionRetriever(
    base_compressor=compressor,
    base_retriever=retriever
)

# Использовать в цепи
from langchain.chains import RetrievalQA
qa_chain = RetrievalQA.from_chain_type(
    llm=llm,
    retriever=compression_retriever
)

result = qa_chain.run("Что такое LLM?")
```

## Агенты в LangChain

```python
from langchain.agents import initialize_agent, Tool
from langchain.agents import AgentType
from langchain.tools import tool

@tool
def calculate(expression: str):
    """Вычислить математическое выражение"""
    return eval(expression)

tools = [
    Tool(
        name="Calculator",
        func=calculate,
        description="Используйте для математических вычислений"
    )
]

agent = initialize_agent(
    tools=tools,
    llm=llm,
    agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
    verbose=True
)

agent.run("Сколько будет 2 + 2?")
```

## Преимущества

```text
✓ Много интеграций
✓ Быстро разработка
✓ Документированный код
✓ Активное сообщество
✓ Много примеров

✗ Может быть медленный
✗ Абстракция может быть overhead
✗ Меньше контроля
```

## Когда использовать

```text
Используйте если:
✓ Быстро прототипировать
✓ Нужна RAG
✓ Нужны агенты
✓ Хотите integrate много сервисов

Не используйте если:
✗ Нужна максимальная скорость
✗ Нужен полный контроль
✗ Простой случай (можно прямым вызовом API)
```

## Ресурсы

[LangChain Documentation](https://python.langchain.com)
