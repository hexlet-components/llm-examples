# DeepSeek (Модели DeepSeek)

## Определение

DeepSeek — это китайская компания, разрабатывающая продвинутые языковые модели и специализированные решения для различных задач.

## Модели DeepSeek

```text
DeepSeek-Coder
- Специализирована для кодирования
- Размер: 1.3B, 6.7B, 33B
- Качество: Отличное для кода
- Поддержка: 87 языков программирования

DeepSeek-LLM
- Основная модель
- Размер: 7B, 67B
- Качество: Очень хорошо
- Особенности: Длинный контекст

DeepSeek-V2
- Новая архитектура
- MoE (Mixture of Experts)
- Очень эффективна
```

## Характеристики

```text
DeepSeek-Coder 33B
- Точность кода: 80%+
- Поддерживает: 87 языков
- Context: 4K или 16K токенов
- Специализирована на Python, Java, C++

DeepSeek-LLM 67B
- Общее назначение
- Context: 4K токенов
- Качество: Сравнимо с Llama 2 70B
- Производительность: Хорошо оптимизирована
```

## Как использовать

```bash
# Ollama (когда будет поддержка)
ollama run deepseek-coder:33b

# Hugging Face
from transformers import AutoModelForCausalLM, AutoTokenizer

model_name = "deepseek-ai/deepseek-coder-33b"
model = AutoModelForCausalLM.from_pretrained(model_name)
tokenizer = AutoTokenizer.from_pretrained(model_name)
```

## Преимущества

```text
✓ Отличны для кодирования
✓ Open source
✓ Хорошее качество
✓ Эффективные архитектуры
✓ Поддержка множества языков программирования
```

## Сравнение

```text
DeepSeek-Coder vs GitHub Copilot
- DeepSeek: Open source, можно запустить локально
- Copilot: Лучшая интеграция, облачный сервис

DeepSeek-LLM vs Llama 3
- DeepSeek: Может быть быстрее
- Llama: Более проверенная, лучше поддержка
```

## Ресурсы

[DeepSeek GitHub](https://github.com/deepseek-ai)
