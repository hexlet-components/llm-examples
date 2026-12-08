"""Эталон Части 1. Мини-агент read-сценария: «сколько списали за подписки?»

Запуск: python solution/agent.py   (.env берётся из корня ДЗ)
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

load_dotenv(Path(__file__).parent.parent / ".env")

BASE_URL = os.getenv("LLM_BASE_URL", "http://127.0.0.1:8081/v1")
API_KEY = os.getenv("LLM_API_KEY", "llama")
MODEL = os.getenv("LLM_MODEL", "qwen3-8b")

MOCKS = Path(__file__).parent.parent / "mocks" / "transactions.json"
EXPECTED_SUBSCRIPTIONS_TOTAL = 1914.00

MAX_TOOL_STEPS = 3
GEN_TEMPERATURE = 0.1
GEN_MAX_TOKENS = 512

BANK_SYSTEM_PROMPT = (
    "/no_think\n"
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


TOOLS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "get_subscription_charges",
            "description": "Возвращает список списаний по подпискам клиента за указанный месяц.",
            "parameters": {
                "type": "object",
                "properties": {
                    "month": {
                        "type": "string",
                        "description": "Месяц в формате YYYY-MM, например 2026-09.",
                    },
                },
                "required": ["month"],
            },
        },
    }
]


def execute_tool(name: str, arguments: str) -> str:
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


def run_dialog(client: OpenAI, question: str) -> dict:
    messages = [
        {"role": "system", "content": BANK_SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    tool_steps = 0
    finish_reason = "max_steps"
    for _ in range(MAX_TOOL_STEPS + 1):
        resp = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            temperature=GEN_TEMPERATURE,
            max_tokens=GEN_MAX_TOKENS,
        )
        msg = resp.choices[0].message
        calls = msg.tool_calls or []
        if not calls:
            finish_reason = resp.choices[0].finish_reason or "stop"
            return {"answer": msg.content or "", "tool_steps": tool_steps, "finish_reason": finish_reason}
        messages.append(msg)
        for call in calls:
            tool_steps += 1
            result = execute_tool(call.function.name, call.function.arguments)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    return {"answer": "", "tool_steps": tool_steps, "finish_reason": finish_reason}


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
