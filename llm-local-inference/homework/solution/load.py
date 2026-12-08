"""Эталон Части 3. Нагрузочный прогон: N параллельных клиентов, «расчёт vs факт».

Запуск: python solution/load.py --clients 1 --label llama-q4   (.env из корня ДЗ)
"""

import argparse
import asyncio
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import psutil
from dotenv import load_dotenv
from openai import AsyncOpenAI

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8")  # консоль Windows: ₽ и «ток/с» в cp1251 не печатаются

load_dotenv(Path(__file__).parent.parent / ".env")

BASE_URL = os.getenv("LLM_BASE_URL", "http://127.0.0.1:8081/v1")
API_KEY = os.getenv("LLM_API_KEY", "llama")
MODEL = os.getenv("LLM_MODEL", "qwen3-8b")

GEN_TEMPERATURE = 0.1
GEN_MAX_TOKENS = 512

SERVER_PROC_NAMES = {"llama-server", "llama-server.exe", "ollama", "ollama.exe",
                     "LM Studio", "LM Studio.exe", "llama.cpp"}


def fmt(x: float | None, nd=2) -> str:
    return f"{x:.{nd}f}" if x is not None else "—"


def percentile(values: list[float], p: int) -> float:
    ordered = sorted(values)
    idx = int(p / 100 * (len(ordered) - 1))
    return ordered[idx]


async def measure_request(client: AsyncOpenAI, messages: list[dict]) -> dict:
    t0 = time.perf_counter()
    ttft_s = None
    out_tokens = 0
    stream = await client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=GEN_TEMPERATURE,
        max_tokens=GEN_MAX_TOKENS,
        stream=True,
    )
    async for chunk in stream:
        delta = chunk.choices[0].delta.content if chunk.choices else None
        if not delta:
            continue
        if ttft_s is None:
            ttft_s = time.perf_counter() - t0
        out_tokens += 1
    t_end = time.perf_counter()
    if out_tokens == 0 or ttft_s is None:
        return {"ttft_s": ttft_s, "tok_s": None, "out_tokens": out_tokens}
    return {"ttft_s": ttft_s, "tok_s": out_tokens / (t_end - t0), "out_tokens": out_tokens}


def probe_memory() -> dict:
    ram_gb = 0.0
    for proc in psutil.process_iter(["name", "memory_info"]):
        try:
            if proc.info["name"] in SERVER_PROC_NAMES:
                ram_gb += proc.info["memory_info"].rss / (1024 ** 3)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    vram_gb = None
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5,
        )
        if out.returncode == 0 and out.stdout.strip():
            vram_gb = int(out.stdout.strip().splitlines()[0]) / 1024
    except (FileNotFoundError, subprocess.TimeoutExpired, ValueError):
        pass
    return {"ram_gb": ram_gb, "vram_gb": vram_gb}


TOOL_SPEC = (
    "Инструмент get_subscription_charges(month: string, формат 'YYYY-MM') — возвращает "
    "список списаний по подпискам за месяц: date, merchant, amount, total. "
    "Правило: прежде чем отвечать про деньги, вызови инструмент с нужным месяцем."
)
SYSTEM_PROMPT = (
    "/no_think\n"
    "Ты — банковский ассистент. Отвечай кратко, по-русски. Признай инструмент, "
    "если данные о списаниях нужны. " + TOOL_SPEC
)

QUESTIONS = [
    "Сколько денег списали за подписки за прошлый месяц? Посчитай и перечисли.",
    "Проверь подписки за последний месяц: что списывалось и на какую сумму?",
    "Разбери мои списания по подпискам за прошлый месяц, дай итог числом.",
    "Какая сумма ушла на подписки в прошлом месяце? Перечисли сервисы.",
]

TOOL_RESULT_JSON = (
    '{"month": "2026-09", "charges": ['
    '{"date": "2026-09-01", "merchant": "Яндекс Плюс", "amount": 399.00}, '
    '{"date": "2026-09-03", "merchant": "Кинопоиск", "amount": 299.00}, '
    '{"date": "2026-09-08", "merchant": "Облако 200 ГБ", "amount": 199.00}, '
    '{"date": "2026-09-12", "merchant": "Музыкальный сервис", "amount": 269.00}, '
    '{"date": "2026-09-15", "merchant": "Онлайн-библиотека", "amount": 149.00}, '
    '{"date": "2026-09-20", "merchant": "Игровой сервис", "amount": 599.00}], '
    '"total": 1914.00}'
)


def build_messages(turn: int, client_id: int) -> list[dict]:
    q = QUESTIONS[client_id % len(QUESTIONS)]
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.append({"role": "user", "content": f"Клиент {client_id}: {q}"})
    if turn > 1:
        messages.append({"role": "assistant", "content": "Вызываю инструмент get_subscription_charges за 2026-09."})
        messages.append({"role": "tool", "name": "get_subscription_charges", "content": TOOL_RESULT_JSON})
        messages.append({"role": "user", "content": "Теперь дай итоговый ответ: сумма и перечень сервисов."})
    return messages


@dataclass
class Record:
    client: int
    turn: int
    ttft_s: float | None = None
    tok_s: float | None = None
    out_tokens: int = 0


@dataclass
class Result:
    records: list[Record] = field(default_factory=list)
    memory: list[dict] = field(default_factory=list)


async def run_client(client: AsyncOpenAI, client_id: int, turns: int, result: Result) -> None:
    for turn in range(1, turns + 1):
        rec = Record(client=client_id, turn=turn)
        m = await measure_request(client, build_messages(turn, client_id))
        rec.ttft_s, rec.tok_s, rec.out_tokens = m["ttft_s"], m["tok_s"], m["out_tokens"]
        result.records.append(rec)
        state = "ok" if rec.tok_s else "FAIL"
        print(f"  клиент {client_id} ход {turn}: ttft={fmt(rec.ttft_s, 3)}s  {fmt(rec.tok_s)} ток/с  ({state})")


async def main_async(args: argparse.Namespace) -> None:
    client = AsyncOpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=300.0)
    result = Result()

    print(f"endpoint: {BASE_URL}   model: {MODEL}   клиентов: {args.clients}   ходов: {args.turns}")
    if args.warmup:
        print("прогрев (в метрики не входит)…")
        await measure_request(client, build_messages(1, 0))

    result.memory.append(probe_memory())
    print("прогон:")
    t0 = time.perf_counter()
    await asyncio.gather(*(run_client(client, i, args.turns, result) for i in range(1, args.clients + 1)))
    wall = time.perf_counter() - t0
    result.memory.append(probe_memory())

    ttfts = [r.ttft_s for r in result.records if r.ttft_s is not None]
    tokss = [r.tok_s for r in result.records if r.tok_s is not None]
    ram = max((m.get("ram_gb") or 0) for m in result.memory)
    vram = max((m.get("vram_gb") or 0) for m in result.memory)

    print()
    print(f"label: {args.label}")
    print("| метрика | значение |")
    print("|---|---|")
    print(f"| клиентов × ходов | {args.clients} × {args.turns} |")
    print(f"| TTFT p50, с | {fmt(percentile(ttfts, 50) if ttfts else None, 3)} |")
    print(f"| TTFT p95, с | {fmt(percentile(ttfts, 95) if ttfts else None, 3)} |")
    print(f"| токенов/с (среднее по запросам) | {fmt(sum(tokss) / len(tokss) if tokss else None)} |")
    print(f"| стенка-время прогона, с | {fmt(wall)} |")
    print(f"| память RAM сервера, ГБ | {fmt(ram or None)} |")
    print(f"| память VRAM, ГБ | {fmt(vram or None)} |")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clients", type=int, default=1)
    parser.add_argument("--turns", type=int, default=2)
    parser.add_argument("--warmup", type=int, default=1)
    parser.add_argument("--label", default="run")
    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
