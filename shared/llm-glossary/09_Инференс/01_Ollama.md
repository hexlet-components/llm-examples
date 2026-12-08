# Ollama (Локальный инференс)

## Определение

Ollama — это open-source приложение для запуска больших языковых моделей локально на вашем компьютере без облака.

## Особенности

```text
✓ Локальное запуск: Никакого интернета не требуется
✓ Приватность: Ваши данные остаются на компьютере
✓ Бесплатно: Полностью open source
✓ Простота: Минимум конфигурации
✓ GPU поддержка: Использует CUDA, Metal (Apple), Vulkan
```

## Поддерживаемые модели

```text
Популярные:
- Llama 2 (Meta)
- Mistral (Mistral AI)
- Qwen (Alibaba)
- Phi (Microsoft)
- Gemma (Google)
- DeepSeek-Coder

Большие модели:
- Llama 2 70B
- Mistral 8x7B (MoE)

Маленькие и быстрые:
- Phi 2 (2.7B)
- Orca Mini
```

## Установка и использование

```bash
# Установка
brew install ollama  # на macOS
# или скачать с ollama.com

# Запуск модели
ollama run llama2

# В интерактивном режиме
> Что такое Python?
# Модель генерирует ответ

# Выход
/bye
```

## API использование

```python
import requests
import json

response = requests.post(
    'http://localhost:11434/api/generate',
    json={
        'model': 'llama2',
        'prompt': 'Что такое Python?',
        'stream': False
    }
)

result = response.json()
print(result['response'])
```

## Преимущества Ollama

```text
✓ Полная приватность
✓ Не нужен интернет
✓ Нет ограничений по использованию
✓ Бесплатно
✓ Расширяемый через API

✗ Медленнее облака (зависит от GPU)
✗ Требует ресурсов на компьютере
✗ Качество немного ниже GPT-4
```

## Ресурсы

[Ollama Official](https://ollama.com)
