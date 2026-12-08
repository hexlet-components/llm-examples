# PII Detection (Выявление персональных данных)

## Определение

PII Detection — это автоматическое выявление и классификация персональной информации (телефоны, адреса, имена, др.) в текстах.

## Типы PII

```text
Идентификаторы:
- Имена и фамилии
- Номера паспортов
- Номера социального обеспечения
- IDs

Контакты:
- Email адреса
- Телефонные номера
- Почтовые адреса

Финансовая информация:
- Номера кредитных карт
- Банковские счета
- Инвестиционные счета

Медицинская информация:
- Номера истории болезни
- Диагнозы
- Лекарства

Другое:
- IP адреса
- Номера паспортов
- Водительские права
```

## Инструменты

### Microsoft Presidio

```python
from presidio_analyzer import AnalyzerEngine

analyzer = AnalyzerEngine()

text = "Моё имя Иван, мой телефон +79999999999"
results = analyzer.analyze(text=text, language="ru")

for result in results:
    print(f"{result.entity_type}: {text[result.start:result.end]}")
    # OUTPUT: PERSON: Иван
    #         PHONE_NUMBER: +79999999999
```

### spaCy с PII recognition

```python
import spacy

nlp = spacy.load("en_core_web_sm")
doc = nlp("John lives at 123 Main St. His phone is 555-1234")

for ent in doc.ents:
    if ent.label_ in ["PERSON", "GPE", "PHONE_NUMBER"]:
        print(f"PII Found: {ent.text} ({ent.label_})")
```

### Regular Expressions

```python
import re

# Простое регулярное выражение для email
email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
text = "Contact me at john@example.com"
emails = re.findall(email_pattern, text)
print(emails)  # ['john@example.com']
```

## Применение

```text
Защита данных:
- Маскирование PII перед логированием
- Редактирование перед сохранением

Соответствие регуляции:
- GDPR: Выявление и защита данных
- CCPA: Управление персональными данными

Аудит безопасности:
- Поиск утечек в логах
- Проверка хранимых данных
```

## Лучшие практики

```text
✓ Использовать несколько методов
✓ Регулярно сканировать данные
✓ Автоматизировать маскирование
✓ Логировать обнаруженный PII
✓ Обновлять паттерны
```

## Ресурсы

[Microsoft Presidio](https://microsoft.github.io/presidio/)
