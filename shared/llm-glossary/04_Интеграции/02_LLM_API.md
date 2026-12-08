# LLM API (API языковых моделей)

## Определение

LLM API — это программный интерфейс для доступа к языковым моделям через HTTP запросы. Позволяет использовать модель в своих приложениях без локального развёртывания.

## Популярные LLM API

```text
OpenAI API
- Модели: GPT-4, GPT-3.5, Embeddings
- Функции: Chat, Completion, Embeddings, Images
- Цена: Pay-as-you-go, по токенам

Anthropic API (Claude)
- Модель: Claude 3
- Функции: Chat, Vision
- Особенность: Длинный контекст (200k токенов)

Google API (Gemini)
- Модель: Gemini Pro
- Функции: Text, Multimodal
- Интеграция: С сервисами Google

Meta API (Llama)
- Модель: Llama 2
- Развёртывание: На своих серверах
- Лицензия: Open source
```

## Базовый пример использования

```python
import openai

response = openai.ChatCompletion.create(
    model="gpt-4",
    messages=[
        {"role": "system", "content": "Ты полезный ассистент"},
        {"role": "user", "content": "Как работает API?"}
    ],
    temperature=0.7,
    max_tokens=500
)

print(response.choices[0].message.content)
```

## Типы запросов

```text
1. Chat Completion
   Input: Сообщение пользователя
   Output: Ответ модели
   Используется для диалогов

2. Text Completion
   Input: Начало текста
   Output: Продолжение
   Используется редко (legacy)

3. Embeddings
   Input: Текст
   Output: Вектор
   Используется для поиска и анализа

4. Image Generation
   Input: Описание
   Output: Изображение
   Используется для генерации картинок
```

## Параметры запроса

```text
- model: Какая модель использовать
- messages: История сообщений
- temperature: Творчество (0-2)
- max_tokens: Максимум токенов в ответе
- top_p: Вероятностная выборка
- frequency_penalty: Штраф за повторение
- presence_penalty: Штраф за присутствие токена
```

## Обработка ответа

```text
{
    "id": "chatcmpl-...",
    "object": "chat.completion",
    "created": 1234567890,
    "model": "gpt-4",
    "choices": [
        {
            "index": 0,
            "message": {
                "role": "assistant",
                "content": "Ответ модели"
            },
            "finish_reason": "stop"
        }
    ],
    "usage": {
        "prompt_tokens": 50,
        "completion_tokens": 100,
        "total_tokens": 150
    }
}
```

## Ресурсы

[OpenAI Documentation](https://platform.openai.com/docs)
