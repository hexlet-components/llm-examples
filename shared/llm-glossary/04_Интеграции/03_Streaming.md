# Streaming (Потоковая генерация)

## Определение

Streaming — это генерация ответа токен за токеном в реальном времени, позволяя пользователю видеть результат по мере его создания.

## Как это работает

```text
Без Streaming (обычно):
User: "Напиши статью"
...
[ждёт 10 секунд полностью обрабатывает]
...
Model: "Вся статья целиком"

Со Streaming:
User: "Напиши статью"
Model: "Статья о... " [токен 1]
Model: "... важности... " [токен 2]
Model: "... образования... " [токен 3]
...
[пользователь видит результат в реальном времени]
```

## Преимущества

```text
✓ Восприятие скорости: Кажется быстрее
✓ Улучшенный UX: Пользователь видит прогресс
✓ Ранний выход: Можно остановить если не нравится
✓ Снижение тревоги: Не нужно ждать в полной тишине
```

## Недостатки

```text
✗ Сложнее в реализации
✗ Нельзя переделать ответ полностью
✗ Немного медленнее общее время (overhead)
```

## Примеры реализации

```python
# OpenAI API с Streaming
import openai

response = openai.ChatCompletion.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Напиши стихотворение"}],
    stream=True
)

for chunk in response:
    print(chunk.choices[0].delta.content, end='', flush=True)

# Ollama с Streaming
import requests

response = requests.post(
    'http://localhost:11434/api/generate',
    json={
        'model': 'llama2',
        'prompt': 'Напиши стихотворение',
        'stream': True
    },
    stream=True
)

for line in response.iter_lines():
    # Обработка каждого токена
    pass
```

## Фронтенд реализация

```javascript
// JavaScript пример
const response = await fetch('/api/chat', {
    method: 'POST',
    body: JSON.stringify({message: userMessage})
});

const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
    const {done, value} = await reader.read();
    if (done) break;
    const chunk = decoder.decode(value);
    // Добавить токен на экран в реальном времени
    displayArea.textContent += chunk;
}
```

## Использование в приложениях

```text
Чат приложения: Потоковая генерация ответов
Code completion: Показ предложений по типу
Translators: Постепенное появление перевода
Content generation: Показ создания контента
```

## Ресурсы

[OpenAI Streaming](https://platform.openai.com/docs)
