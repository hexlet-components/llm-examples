"""Часть 1. Мини-агент read-сценария: «сколько списали за подписки за прошлый месяц?»

Один клиент, один сценарий, один инструмент. Агент ходит в любой OpenAI-compatible
endpoint из .env — локальный стек или облако, код не меняется.

Запуск:
    python agent.py                 # один прогон диалога
    python agent.py --question "Сколько я потратил на подписки за сентябрь?"

Что должно получиться: агент вызывает get_subscription_charges за 2026-09 и
возвращает сумму 1914.00 ₽ (см. EXPECTED_SUBSCRIPTIONS_TOTAL ниже).
"""

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8")  # консоль Windows: ₽ и «ток/с» в cp1251 не печатаются

load_dotenv()

BASE_URL = os.getenv("LLM_BASE_URL", "http://127.0.0.1:8081/v1")
API_KEY = os.getenv("LLM_API_KEY", "llama")
MODEL = os.getenv("LLM_MODEL", "qwen3-8b")

MOCKS = Path(__file__).parent / "mocks" / "transactions.json"
EXPECTED_SUBSCRIPTIONS_TOTAL = 1914.00  # сентябрь 2026, для самопроверки

MAX_TOOL_STEPS = 3  # агентный цикл: не больше трёх вызовов инструмента на диалог

# Детерминизм для агента: temperature около нуля, лимит генерации задан явно
# (дефолт num_predict=128 в Ollama молча обрежет ответ — ловушка из занятия).
GEN_TEMPERATURE = 0.1
GEN_MAX_TOKENS = 512

BANK_SYSTEM_PROMPT = (
    "/no_think\n"  # qwen3 «думает» по умолчанию: размышления удлиняют ответы и ломают замеры
    "Ты — банковский ассистент. Отвечай кратко, по-русски, суммой в рублях.\n"
    "Сегодня 2026-10-13; «прошлый месяц» — это 2026-09.\n"
    "У тебя есть инструмент get_subscription_charges(month): он возвращает список "
    "списаний по подпискам за месяц в формате YYYY-MM.\n"
    "Правило: сначала вызови инструмент с нужным месяцем, только потом отвечай. "
    "Если запрос не про подписки — отвечай без инструмента."
)


def make_client() -> OpenAI:
    return OpenAI(base_url=BASE_URL, api_key=API_KEY)


def load_transactions() -> list[dict]:
    data = json.loads(MOCKS.read_text(encoding="utf-8"))
    return data["transactions"]


# ── TODO(шаг 1): схема инструмента ─────────────────────────────────────────
# Опиши tool в формате OpenAI function calling: имя get_subscription_charges,
# один параметр month (string, формат "YYYY-MM", description обязателен —
# малая модель читает его внимательнее, чем системный промпт).
TOOLS: list[dict] = [
    # {
    #     "type": "function",
    #     "function": {
    #         "name": "...",
    #         "description": "...",
    #         "parameters": {...},
    #     },
    # }
]


def execute_tool(name: str, arguments: str) -> str:
    """Готово: исполняет вызов инструмента над моком и возвращает JSON-строку."""
    if name != "get_subscription_charges":
        return json.dumps({"error": f"unknown tool {name}"}, ensure_ascii=False)
    month = json.loads(arguments).get("month", "")
    rows = [
        {"date": t["date"], "merchant": t["merchant"], "amount": t["amount"]}
        for t in load_transactions()
        if t["category"] == "подписка" and t["date"].startswith(month)
    ]
    return json.dumps(
        {"month": month, "charges": rows, "total": round(sum(r["amount"] for r in rows), 2)},
        ensure_ascii=False,
    )


# ── TODO(шаг 2): агентный цикл с tool calling ──────────────────────────────
def run_dialog(client: OpenAI, question: str) -> dict:
    """Цикл: messages → ответ модели → если tool_calls — исполнить, дополнить
    messages, повторить. Максимум MAX_TOOL_STEPS инструментальных шагов.

    Верни {"answer": str, "tool_steps": int, "finish_reason": str}.
    Подсказки:
      - messages стартуют как [system BANK_SYSTEM_PROMPT, user question];
      - stream=False: замер латентности делает load.py, здесь важна логика;
      - response.choices[0].message.tool_calls — список вызовов; у каждого
        .function.name и .function.arguments (строка JSON);
      - результат инструмента добавляй сообщением role="tool" с tool_call_id.
    """
    raise NotImplementedError("TODO(шаг 2): реализуй цикл tool calling")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--question", default="Сколько денег списали за подписки за прошлый месяц?")
    args = parser.parse_args()

    client = make_client()
    result = run_dialog(client, args.question)

    print(f"endpoint : {BASE_URL}  (model: {MODEL})")
    print(f"инструмент вызывался шагов: {result['tool_steps']}")
    print(f"ответ    : {result['answer']}")

    total = EXPECTED_SUBSCRIPTIONS_TOTAL
    if str(total) in result["answer"].replace(" ", "") or f"{total:.2f}".replace(".", ",") in result["answer"]:
        print(f"самопроверка: OK — ожидаемая сумма {total:.2f} ₽ найдена в ответе")
    else:
        print(f"самопроверка: НЕ СОШЛОСЬ — ожидается {total:.2f} ₽ за сентябрь 2026")


if __name__ == "__main__":
    main()
