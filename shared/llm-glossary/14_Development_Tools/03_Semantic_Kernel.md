# Semantic Kernel

## Определение

Semantic Kernel — это SDK от Microsoft для разработки приложений на основе LLM, похож на LangChain но разработан Microsoft.

## Основные концепции

```text
1. Kernel
   - Главный объект приложения
   - Управляет плагинами и функциями

2. Plugins
   - Набор функций
   - Могут быть Native (C#) или Semantic (промпты)

3. Skills
   - Коллекция связанных функций
   - Например "WritingSkill" с функциями для письма

4. Functions
   - Native: C# функции
   - Semantic: Промпты + LLM

5. Memory
   - Хранилище информации
   - Семантическое и эпизодическое
```

## Архитектура

```text
Kernel
  ├── Plugins
  │   ├── WritingPlugin
  │   │   ├── Summarize()
  │   │   └── EditorialReview()
  │   ├── AnalysisPlugin
  │   │   ├── Classify()
  │   │   └── Analyze()
  │   └── SearchPlugin
  │       └── Search()
  ├── Memory
  └── Connectors (OpenAI, Azure, etc.)
```

## Использование

```csharp
// C#/C++ код

using Microsoft.SemanticKernel;
using Microsoft.SemanticKernel.Plugins.Core;

// Создать kernel
var kernel = Kernel.CreateBuilder()
    .AddOpenAIChatCompletion("gpt-3.5-turbo", apiKey)
    .Build();

// Добавить плагин
kernel.Plugins.AddFromType<TextPlugin>();

// Вызвать функцию
var result = await kernel.InvokeAsync(
    "TextPlugin",
    "Summarize",
    new() { ["input"] = "Длинный текст..." }
);

Console.WriteLine(result);
```

## Семантические функции

```text
Создать промпт (skprompt.txt):

"Summarize the following text in {{$length}} sentences:
{{$input}}

Summary:"

Использовать:
var summarize = kernel.CreateFunctionFromPrompt(
    promptTemplate,
    new OpenAIPromptExecutionSettings()
);

var result = await kernel.InvokeAsync(summarize,
    new() {
        ["input"] = "Длинный текст...",
        ["length"] = "3"
    }
);
```

## Native Functions

```csharp
public class CalculatorPlugin
{
    [KernelFunction]
    public int Add(int a, int b)
    {
        return a + b;
    }

    [KernelFunction]
    public int Multiply(int a, int b)
    {
        return a * b;
    }
}

kernel.Plugins.AddFromType<CalculatorPlugin>();
```

## Chains (Planner)

```csharp
var planner = new SequentialPlanner();

var goal = "Напиши резюме для вакансии Senior LLM Engineer";

var plan = await planner.CreatePlanAsync(kernel, goal);

var result = await kernel.InvokeAsync(plan);

Console.WriteLine(result);
```

## Memory

```csharp
// Семантическая память
var memory = new SemanticTextMemory(
    new OpenAITextEmbeddingGenerationService("text-embedding-ada-002", apiKey),
    new VolatileMemoryStore()
);

// Сохранить
await memory.SaveInformationAsync(
    "about_me",
    id: "info1",
    text: "Я Junior LLM разработчик"
);

// Поиск
var result = await memory.SearchAsync(
    "about_me",
    "Какой опыт?",
    limit: 1,
    minRelevanceScore: 0.3
);
```

## Сравнение с LangChain

```text
LangChain (Python):
- Открытый исходный код
- Активное сообщество
- Очень популярен
- Более зрелый

Semantic Kernel (C#, Python):
- От Microsoft
- Интеграция с Microsoft сервисами
- Меньше сообщество
- Более молодой
```

## Преимущества

```text
✓ От Microsoft
✓ Хорошо работает с Azure OpenAI
✓ Интеграция с .NET экосистемой
✓ Поддержка разных языков
✓ Гибкая архитектура

✗ Меньше документации
✗ Меньше примеров
✗ Меньше интеграций
```

## Ресурсы

[Semantic Kernel GitHub](https://github.com/microsoft/semantic-kernel)
