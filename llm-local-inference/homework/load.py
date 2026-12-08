"""Часть 3. Нагрузочный прогон: N параллельных клиентов и сверка «расчёт vs факт».

Каждый клиент — диалог в форме агента из Части 1 (системный промпт с описанием
инструмента → вопрос → результат инструмента → финальный ответ), контекст растёт
от хода к ходу. Исполнение инструмента не эмулируем — замеряем инференс, а не логику.

    python load.py --clients 1 --label llama-q4     # замер одного клиента (сравнение квантов)
    python load.py --clients 3 --label llama-q4     # нагрузка из расчёта Части 2

Сверка с расчётом:
    - память: факт (этот вывод) против M из calc.py — сходимость в пределах ~±20%;
    - «модель целиком в VRAM/RAM»: роста памяти и обвала токенов/с быть не должно
      (обвал в разы = молчаливый offload);
    - перегрузка: запусти --clients N_max+1 и опиши, что изменилось.
"""

import argparse
import asyncio
import os
import sys
import time
from dataclasses import dataclass, field

from dotenv import load_dotenv
from openai import AsyncOpenAI

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8")  # консоль Windows: ₽ и «ток/с» в cp1251 не печатаются

load_dotenv()

BASE_URL = os.getenv("LLM_BASE_URL", "http://127.0.0.1:8081/v1")
API_KEY = os.getenv("LLM_API_KEY", "llama")
MODEL = os.getenv("LLM_MODEL", "qwen3-8b")

GEN_TEMPERATURE = 0.1
GEN_MAX_TOKENS = 512

# Системный промпт с описанием инструмента — как в agent.py, чтобы форма промпта
# соответствовала реальному агентному контуру (~500 токенов с инструментом).
TOOL_SPEC = (
    "Инструмент get_subscription_charges(month: string, формат 'YYYY-MM') — возвращает "
    "список списаний по подпискам за месяц: date, merchant, amount, total. "
    "Правило: прежде чем отвечать про деньги, вызови инструмент с нужным месяцем."
)
SYSTEM_PROMPT = (
    "/no_think\n"  # qwen3 «думает» по умолчанию: TTFT должен мерить prefill, а не размышления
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
    """Диалог с растущим контекстом: ход 1 — вопрос, ход 2 — результат инструмента."""
    q = QUESTIONS[client_id % len(QUESTIONS)]
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if turn == 1:
        messages.append({"role": "user", "content": f"Клиент {client_id}: {q}"})
    else:
        messages.append({"role": "user", "content": f"Клиент {client_id}: {q}"})
        messages.append({"role": "assistant", "content": "Вызываю инструмент get_subscription_charges за 2026-09."})
        messages.append({"role": "tool", "name": "get_subscription_charges", "content": TOOL_RESULT_JSON})
        messages.append({"role": "user", "content": "Теперь дай итоговый ответ: сумма и перечень сервисов."})
    return messages


# ── TODO(шаг 1): перцентиль ────────────────────────────────────────────────
def percentile(values: list[float], p: int) -> float:
    """p50/p95 по отсортированному списку: индекс p/100 × (n−1), без интерполяции."""
    raise NotImplementedError("TODO(шаг 1): перцентиль")


# ── TODO(шаг 2): замер одного стрим-запроса ────────────────────────────────
async def measure_request(client: AsyncOpenAI, messages: list[dict]) -> dict:
    """Стрим-запрос; вернуть {'ttft_s', 'tok_s', 'out_tokens'}.

    Каркас уже собирает чанки; осталось:
      - при ПЕРВОМ чанке с контентом зафиксировать ttft = now − t0;
      - в конце: tok_s = out_tokens / (now − t_first), где t_first — время первого чанка.
    """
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
        # TODO(шаг 2): первый чанк → ttft_s; каждый чанк ≈ 1 токен
        out_tokens += 1
    if out_tokens == 0:
        return {"ttft_s": None, "tok_s": None, "out_tokens": 0}
    # TODO(шаг 2): посчитай tok_s по времени от первого чанка до конца
    return {"ttft_s": ttft_s, "tok_s": None, "out_tokens": out_tokens}


# ── TODO(шаг 3): память сервера ────────────────────────────────────────────
def probe_memory() -> dict:
    """Верни {'ram_gb': float, 'vram_gb': float | None}.

    ram_gb — суммарный RSS процессов инференс-сервера (psutil.process_iter:
    имена 'llama-server', 'ollama', 'LM Studio', 'ollama.exe', 'llama-server.exe').
    vram_gb — `nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits`
    через subprocess, если nvidia-smi есть; иначе None (Vulkan/AMD — по логу сервера).
    """
    raise NotImplementedError("TODO(шаг 3): память сервера")


# ── ниже: оркестрация и отчёт (готово) ─────────────────────────────────────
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
        print(f"  клиент {client_id} ход {turn}: ttft={fmt(rec.ttft_s)}s  {fmt(rec.tok_s)} ток/с  ({state})")


def fmt(x: float | None, nd=2) -> str:
    return f"{x:.{nd}f}" if x is not None else "—"


async def main_async(args: argparse.Namespace) -> None:
    client = AsyncOpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=300.0)
    result = Result()

    print(f"endpoint: {BASE_URL}   model: {MODEL}   клиентов: {args.clients}   ходов: {args.turns}")
    if args.warmup:
        print("прогрев (в метрики не входит)…")
        await measure_request(client, build_messages(1, 0))

    result.memory.append(probe_memory() if args.clients else {})
    print("прогон:")
    t0 = time.perf_counter()
    await asyncio.gather(*(run_client(client, i, args.turns, result) for i in range(1, args.clients + 1)))
    wall = time.perf_counter() - t0
    result.memory.append(probe_memory())

    ttfts = [r.ttft_s for r in result.records if r.ttft_s is not None]
    tokss = [r.tok_s for r in result.records if r.tok_s is not None]
    ram = max((m.get("ram_gb") or 0) for m in result.memory) if result.memory else 0
    vram = max((m.get("vram_gb") or 0) for m in result.memory) if result.memory else 0

    print()
    print(f"label: {args.label}")
    print(f"| метрика | значение |")
    print(f"|---|---|")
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
