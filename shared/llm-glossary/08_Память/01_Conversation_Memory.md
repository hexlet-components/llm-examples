# Conversation Memory (Память диалога)

## Определение

Conversation Memory — это механизм сохранения истории диалога между пользователем и моделью, позволяющий модели помнить предыдущие сообщения и контекст разговора.

## Типы памяти

```text
1. Short-term Memory
   - История текущего диалога
   - Сохраняется в context window
   - Ограничена размером контекста

2. Long-term Memory
   - Информация сохраняется между диалогами
   - Может быть в БД
   - Пользователь может обращаться позже

3. Semantic Memory
   - Извлечённые факты и знания
   - Обобщённая информация
   - Используется для RAG
```

## Как работает

```text
Диалог 1:
User: "Меня зовут Иван"
Model: "Приятно познакомиться, Иван!"

Диалог 2 (позже):
User: "Привет!"
Model: "Привет, Иван! Рад тебя видеть!"
       (помнит имя из предыдущего диалога)
```

## Реализация

```python
from langchain.memory import ConversationBufferMemory
from langchain.chat_models import ChatOpenAI

memory = ConversationBufferMemory()
llm = ChatOpenAI()

# Добавление сообщений
memory.chat_memory.add_user_message("Привет!")
memory.chat_memory.add_ai_message("Привет! Как дела?")

# Получение истории
history = memory.load_memory_variables({})
print(history['history'])
```

## Проблемы

```text
✗ Размер контекста
   Длинная история может превысить лимит токенов

✗ Забывчивость
   LLM могут игнорировать раннюю часть истории

✗ Galluci nations
   Модель может ошибочно припомнить события

✗ Приватность
   Хранение истории может быть проблема
```

## Решения

```text
1. Summarization
   Сжатие старой истории в краткое резюме

2. Selective Memory
   Выбор только релевантных частей истории

3. Sliding Window
   Сохранение только последних N сообщений

4. Embedding-based
   Хранение эмбеддингов ключевых факты
```

## Ресурсы

[LangChain Memory](https://python.langchain.com)
