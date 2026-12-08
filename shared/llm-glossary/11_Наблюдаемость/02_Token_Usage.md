# Token Usage (Учёт токенов)

## Определение

Token Usage — это отслеживание и анализ количества используемых токенов для контроля затрат и производительности LLM систем.

## Компоненты использования

```text
Запрос:
- Input tokens: токены в prompts
- System tokens: токены в system instructions

Ответ:
- Output tokens: токены в ответе

Итого:
- Total tokens: input + output
```

## Расчёт стоимости

```text
Пример с OpenAI GPT-4:
- Input: $0.03 за 1K токенов
- Output: $0.06 за 1K токенов

Запрос:
- Input: 100 токенов
- Output: 150 токенов
- Стоимость: (100 * 0.03 + 150 * 0.06) / 1000 = $0.0129
```

## Мониторинг использования

```python
import openai

response = openai.ChatCompletion.create(
    model="gpt-4",
    messages=[...]
)

# Получение информации об использовании
tokens_used = response.usage
print(f"Prompt tokens: {tokens_used.prompt_tokens}")
print(f"Completion tokens: {tokens_used.completion_tokens}")
print(f"Total tokens: {tokens_used.total_tokens}")

# Расчёт стоимости
input_cost = tokens_used.prompt_tokens * 0.03 / 1000
output_cost = tokens_used.completion_tokens * 0.06 / 1000
total_cost = input_cost + output_cost
print(f"Total cost: ${total_cost:.4f}")
```

## Оптимизация использования

```text
1. Сокращение input tokens
   - Используйте RAG вместо контекста
   - Сжимайте историю
   - Убирайте ненужный контекст

2. Контроль output tokens
   - Устанавливайте max_tokens
   - Запрашивайте краткие ответы
   - Используйте summarization

3. Выбор модели
   - Меньшие модели дешевле
   - Gpt-3.5 дешевле GPT-4
   - Локальные модели - бесплатно
```

## Инструменты мониторинга

```text
- Langfuse: Полный контроль затрат
- OpenAI Dashboard: Встроенная статистика
- Cost Tracker: Кастомные решения
- Langchain callbacks: Логирование использования
```

## Лучшие практики

```text
✓ Логировать все запросы
✓ Регулярно анализировать затраты
✓ Установить бюджеты и лимиты
✓ Оптимизировать hot paths
✓ Использовать кэширование
```

## Ресурсы

[Langfuse](https://langfuse.com)
