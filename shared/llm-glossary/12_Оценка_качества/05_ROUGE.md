# ROUGE Score (Метрика суммаризации)

## Определение

ROUGE (Recall-Oriented Understudy for Gisting Evaluation) — это метрика для оценки качества суммаризации и других задач сокращения текста.

## Основные метрики

```text
ROUGE-N
- Совпадение N-грамм
- Похожа на BLEU, но использует recall

ROUGE-L
- Longest Common Subsequence
- Учитывает последовательность слов

ROUGE-W
- Weighted ROUGE-L
- Ассоциирует вес с длиной последовательности

ROUGE-S
- Skip-gram (слова не обязательно рядом)
```

## Расчёт

```text
Эталон суммаризация:
"Кошки любят спать на солнышке"

Сгенерированная суммаризация:
"Кошки спят на солнце"

ROUGE-1 (unigrams):
Совпадение: кошки, спят, на, солнце
Recall: 4/6 ≈ 67%

ROUGE-L (LCS):
Longest common subsequence: "кошки ... спят на солн..."
Recall: 4/6 ≈ 67%
```

## Пример с Python

```python
from rouge_score import rouge_scorer

scorer = rouge_scorer.RougeScorer(['rouge1', 'rougeL'], use_stemmer=True)

reference = "Кошки любят спать на солнышке"
hypothesis = "Кошки спят на солнце"

scores = scorer.score(reference, hypothesis)

print(f"ROUGE-1: {scores['rouge1']}")
# ROUGE-1: precision=0.50, recall=0.67, fmeasure=0.57

print(f"ROUGE-L: {scores['rougeL']}")
# ROUGE-L: precision=0.50, recall=0.67, fmeasure=0.57
```

## Интерпретация

```text
F1 Score (комбинация precision и recall):
< 30%: Плохо
30-40%: Среднее
40-50%: Хорошо
50%+: Очень хорошо

Для новостных суммаризаций:
Оценка >40% считается хорошей
```

## Использование

```text
Хорошо для:
- Суммаризация
- Экстрактивные задачи
- Сравнение с эталоном

Не идеально для:
- Абстрактивная суммаризация (может быть неправильна)
- Творческие варианты
- Полностью переработанный текст
```

## Сравнение с BLEU

```text
BLEU:
- Использует precision
- Для перевода
- Stricter

ROUGE:
- Использует recall
- Для суммаризации
- Более лояльна
```

## Ресурсы

[ROUGE Scorer](https://github.com/google-research/google-research/tree/master/rouge)
