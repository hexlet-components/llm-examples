# AutoGen (Multi-Agent Framework)

## Определение

AutoGen — это фреймворк от Microsoft для создания систем с несколькими LLM агентами, которые могут общаться и работать вместе.

## История

```text
Разработан: Microsoft
Назначение: Упростить создание multi-agent систем
Отличие от Crew AI: Более гибкий, больше контроля
```

## Основные концепции

```text
1. Agent
   - ConversableAgent: может вести диалог
   - AssistantAgent: помощник (использует LLM)
   - UserProxyAgent: пользователь (вводит информацию)

2. Conversation
   - Диалог между 2+ агентами
   - Сообщения передаются между ними

3. Function Calling
   - Агенты могут вызывать функции
   - Результаты передаются другим агентам

4. Termination
   - Условие завершения разговора
   - max_consecutive_auto_reply
   - is_termination_msg
```

## Использование

```python
from autogen import AssistantAgent, UserProxyAgent

# Создать агентов
assistant = AssistantAgent(
    name="Analyst",
    llm_config={"model": "gpt-4", "api_key": "..."}
)

user_proxy = UserProxyAgent(
    name="User",
    human_input_mode="ALWAYS",  # всегда просить input
    code_execution_config=False,
)

# Запустить беседу
user_proxy.initiate_chat(
    assistant,
    message="Проанализируй данные продаж за Q1"
)
```

## Более сложный пример

```python
from autogen import AssistantAgent, GroupChat, GroupChatManager

# Создать несколько агентов
researcher = AssistantAgent(
    name="Researcher",
    system_message="Ты исследователь. Собирай информацию.",
    llm_config={"model": "gpt-4"}
)

writer = AssistantAgent(
    name="Writer",
    system_message="Ты писатель. Пиши статьи.",
    llm_config={"model": "gpt-4"}
)

editor = AssistantAgent(
    name="Editor",
    system_message="Ты редактор. Проверяй и улучшай.",
    llm_config={"model": "gpt-4"}
)

user = UserProxyAgent(
    name="User",
    human_input_mode="ALWAYS",
    code_execution_config=False,
)

# Group chat
groupchat = GroupChat(
    agents=[researcher, writer, editor, user],
    messages=[],
    max_round=10,
)

# Manager
manager = GroupChatManager(
    groupchat=groupchat,
    llm_config={"model": "gpt-4"}
)

# Запустить
user.initiate_chat(
    manager,
    message="Напишите статью про LLM"
)
```

## Function Calling

```python
def calculate_sum(a: int, b: int) -> int:
    """Сложить два числа"""
    return a + b

# Зарегистрировать функцию
assistant.register_function(
    function=calculate_sum,
    caller=assistant,
)

# Теперь агент может использовать calculate_sum
message = user_proxy.initiate_chat(
    assistant,
    message="Сколько будет 5 + 3?"
)
```

## Система сообщений

```text
User: "Напиши код для обработки CSV"
  ↓
Assistant: "Пишу..."
  ↓
Code Executor: выполняет код
  ↓
Assistant: видит результат
  ↓
User: получает финальный ответ
```

## Termination Conditions

```python
# Условия остановки
def is_termination_msg(msg):
    return "TERMINATE" in msg["content"]

# Максимум раундов
max_consecutive_auto_reply=3

# Ручное завершение
# Пользователь вводит "EXIT"
```

## Vs Crew AI

```text
AutoGen:
- От Microsoft
- Более гибкий
- Больше контроля
- Group chat встроен

Crew AI:
- От стартапа
- Проще API
- Иерархические процессы
- Меньше code boilerplate
```

## Лучшие практики

```text
✓ Четко определить роли агентов
✓ Использовать system prompts
✓ Регистрировать функции
✓ Установить termination conditions
✓ Логировать все сообщения
✓ Тестировать в простых случаях
```

## Ресурсы

[AutoGen GitHub](https://github.com/microsoft/autogen)
