# Semantic Chunking (Семантическое разбиение)

## Определение

Semantic Chunking — это разбиение документов на куски на основе семантического смысла, а не фиксированного размера.

## Как это отличается от Fixed-size

```text
Fixed-size chunking:
"Кот сидит на коврике. Коврик красный.
 Кошка ест рыбу. Рыба свежая."

Результат: Разбивается каждые 10 слов
Chunk 1: "Кот сидит на коврике. Коврик красный."
Chunk 2: "Кошка ест рыбу. Рыба свежая."

Проблема: Chunk 1 имеет два разных смысла!

Semantic chunking:
Chunk 1: "Кот сидит на коврике." (факт про кота)
Chunk 2: "Коврик красный." (описание коврика)
Chunk 3: "Кошка ест рыбу." (действие кошки)
Chunk 4: "Рыба свежая." (описание рыбы)

Преимущество: Каждый chunk содержит один смысловой элемент
```

## Методы

### 1. Sentence-based

```python
import nltk
from nltk.tokenize import sent_tokenize

text = "Первое предложение. Второе предложение. Третье."
sentences = sent_tokenize(text)
# Результат: ['Первое предложение.', 'Второе предложение.', 'Третье.']

# Группировка похожих предложений
chunks = []
current_chunk = ""
for sent in sentences:
    current_chunk += " " + sent
    if len(current_chunk.split()) > 20:  # Мин размер chunk
        chunks.append(current_chunk.strip())
        current_chunk = ""
```

### 2. Embedding-based

```python
from sentence_transformers import SentenceTransformer
import numpy as np

model = SentenceTransformer('sentence-transformers/paraphrase-MiniLM-L6-v2')

sentences = [...]  # Разбить на предложения
embeddings = model.encode(sentences)

# Найти похожие предложения
chunks = []
current_chunk = [sentences[0]]
for i in range(1, len(sentences)):
    similarity = np.dot(embeddings[i-1], embeddings[i]) / (
        np.linalg.norm(embeddings[i-1]) * np.linalg.norm(embeddings[i])
    )
    
    if similarity > 0.7:  # Похожи
        current_chunk.append(sentences[i])
    else:  # Новая тема
        chunks.append(" ".join(current_chunk))
        current_chunk = [sentences[i]]
```

## Преимущества

```text
✓ Лучше сохраняет смысл
✓ Лучше для semantic search
✓ Меньше потерь информации
✓ Более релевантные результаты
```

## Недостатки

```text
✗ Медленнее fixed-size
✗ Требует NLP обработки
✗ Сложнее реализовать
✗ Более непредсказуемый размер chunks
```

## Инструменты

```text
LlamaIndex
- Встроенная поддержка
- Различные стратегии

Langchain
- Semantic splitter
- Кастомизация

LLAMA2 chunking
- На основе модели
```

## Ресурсы

[LlamaIndex Chunking](https://docs.llamaindex.ai)
