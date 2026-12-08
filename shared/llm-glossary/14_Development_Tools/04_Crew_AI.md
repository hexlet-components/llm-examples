# Crew AI

## Определение

Crew AI — это фреймворк для создания мультиагентных систем, где несколько AI агентов работают вместе для решения сложных задач.

## Концепция

```text
Проблема:
- Один агент может быть ограничен
- Разные роли требуют разные подходы

Решение Crew AI:
- Несколько специализированных агентов
- Каждый имеет роль, цель, специальность
- Работают вместе на одной задаче

Пример:
Проект:
  - Agent 1: Senior Analyst (анализирует рынок)
  - Agent 2: Writer (пишет статью)
  - Agent 3: Editor (редактирует)
```

## Компоненты

```text
1. Agent
   - Роль (role)
   - Цель (goal)
   - Системный промпт
   - Инструменты (tools)
   - Память

2. Task
   - Описание задачи
   - Агент который её выполняет
   - Ожидаемый результат

3. Crew
   - Коллекция агентов
   - Коллекция задач
   - Процесс выполнения

4. Tools
   - Функции которые могут использовать агенты
   - Search, Browse, Calculate и др.
```

## Использование

```python
from crewai import Agent, Task, Crew, Tool

# Создать агентов
researcher = Agent(
    role="Senior Researcher",
    goal="Найти информацию о LLM",
    backstory="Опытный исследователь с 10 летним опытом",
)

writer = Agent(
    role="Content Writer",
    goal="Написать интересную статью",
    backstory="Писатель с талантом объяснять сложное",
)

# Создать задачи
research_task = Task(
    description="Найти топ 5 LLM моделей 2024",
    agent=researcher,
    expected_output="Список с описаниями"
)

write_task = Task(
    description="Написать статью на основе исследования",
    agent=writer,
    expected_output="Готовая статья 500 слов"
)

# Создать crew
crew = Crew(
    agents=[researcher, writer],
    tasks=[research_task, write_task]
)

# Выполнить
result = crew.kickoff()
print(result)
```

## Процессы выполнения

```text
1. Sequential Process
   Task 1 → Task 2 → Task 3
   Выполнение по очереди

2. Hierarchical Process
   Boss Agent координирует других
   Boss распределяет задачи
   Подчинённые выполняют
   Boss проверяет результаты
```

## Tools

```python
from crewai_tools import tool

@tool
def search_web(query):
    """Поиск в интернете"""
    # Реализация
    pass

@tool
def read_file(filename):
    """Чтение файла"""
    with open(filename) as f:
        return f.read()

@tool
def calculate(expression):
    """Вычислить"""
    return eval(expression)

# Добавить в агента
agent = Agent(
    role="Analyst",
    goal="Анализировать данные",
    tools=[search_web, read_file, calculate]
)
```

## Коммуникация между агентами

```text
Agent 1 результат:
"Информация о LLM:
- GPT-4
- Claude
- Llama"

↓ Передаётся в контекст

Agent 2 использует результат:
"На основе информации о моделях...
напишу статью про..."
```

## Преимущества

```text
✓ Простая API для мультиагентов
✓ Встроенная коммуникация
✓ Распределение задач
✓ Специализация агентов
✓ Хорошая документация

✗ Молодой проект
✗ Может быть дорого (много API вызовов)
✗ Сложнее отладить чем один агент
```

## Когда использовать

```text
Используйте если:
✓ Сложная задача
✓ Нужны разные роли/специальности
✓ Хотите агентов которые работают вместе
✓ Есть четкие этапы работы

Не используйте если:
✗ Простая задача (один агент)
✗ Нужна минимальная задержка
✗ Бюджет ограничен
```

## Ресурсы

[Crew AI GitHub](https://github.com/joaomdmoura/crewAI)
