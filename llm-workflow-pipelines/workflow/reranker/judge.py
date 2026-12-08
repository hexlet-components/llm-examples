"""LLM-as-judge реранжирование через Responses API.

Конвейер:
  1. Если кандидатов <= 1 — пропускаем LLM (экономия токенов).
  2. Билдим промпт, отправляем в YandexGPT.
  3. Парсим ответ (json → regex → числа → fail).
  4. На malformed — retry с усиленным промптом, до max_retries.
  5. После всех retry — pass-through исходного порядка с judge_used=False.
"""

from __future__ import annotations

import json
import re
import urllib.request
from typing import Any

from . import prompt as prompt_mod

RESPONSES_API = "https://rest-assistant.api.cloud.yandex.net/v1/responses"
METADATA_URL = "http://169.254.169.254/computeMetadata/v1/instance/service-accounts/default/token"

_iam_token: str | None = None
_iam_token_ts: float = 0.0
_IAM_TTL = 240.0


def _get_iam_token() -> str:
    global _iam_token, _iam_token_ts
    import time
    now = time.time()
    if _iam_token is not None and (now - _iam_token_ts) < _IAM_TTL:
        return _iam_token

    req = urllib.request.Request(METADATA_URL, headers={"Metadata-Flavor": "Google"})
    with urllib.request.urlopen(req, timeout=5) as r:
        data = json.loads(r.read())
    _iam_token = data["access_token"]
    _iam_token_ts = now
    return _iam_token


def parse_ranking(text: str, n_expected: int) -> list[int] | None:
    """Парсит ответ судьи в список 1-based ID в порядке убывания релевантности.

    Возвращает None если парсинг не удался.
    ID валидируются: только 1..n_expected, без дубликатов.
    Если в ranking не хватает ID — дополняем отсутствующими в исходном порядке.
    """
    text = (text or "").strip()
    if not text:
        return None

    candidates_raw = _try_extract_numbers(text)
    if candidates_raw is None:
        return None

    seen: set[int] = set()
    ranking: list[int] = []
    for raw in candidates_raw:
        if 1 <= raw <= n_expected and raw not in seen:
            seen.add(raw)
            ranking.append(raw)

    if not ranking:
        return None

    # Дополняем отсутствующими ID в исходном порядке
    for i in range(1, n_expected + 1):
        if i not in seen:
            ranking.append(i)

    return ranking


def _try_extract_numbers(text: str) -> list[int] | None:
    # 1) Чистый JSON
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict) and "ranking" in parsed:
            return [int(str(x).strip()) for x in parsed["ranking"]]
    except (json.JSONDecodeError, ValueError, TypeError):
        pass

    # 2) JSON внутри markdown-блока или с окружающим текстом.
    # Внутри скобок допускаем кавычки (модель часто пишет ["1","2"]).
    m = re.search(r'\{\s*"ranking"\s*:\s*\[([^\]]*)\]\s*\}', text, re.DOTALL)
    if m:
        inner = m.group(1)
        nums = [int(s.strip().strip('"').strip("'"))
                for s in re.findall(r'["\']?(\d+)["\']?', inner)]
        if nums:
            return nums

    # 3) Любой массив чисел после слова ranking (в любой форме)
    m = re.search(r'ranking["\']?\s*[:=]\s*\[([^\]]*)\]', text, re.IGNORECASE)
    if m:
        inner = m.group(1)
        nums = [int(s.strip().strip('"').strip("'"))
                for s in re.findall(r'["\']?(\d+)["\']?', inner)]
        if nums:
            return nums

    return None


def _call_yandexgpt(
    system_prompt: str,
    user_prompt: str,
    model_uri: str,
) -> str:
    iam_token = _get_iam_token()
    payload = json.dumps({
        "model": model_uri,
        "input": [{"role": "user", "content": user_prompt}],
        "instructions": system_prompt,
        "temperature": 0.0,
    }).encode("utf-8")

    req = urllib.request.Request(
        RESPONSES_API,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {iam_token}",
        },
    )
    with urllib.request.urlopen(req, timeout=45) as r:
        data = json.loads(r.read())

    for item in data.get("output", []) or []:
        if item.get("type") == "message":
            for c in item.get("content", []) or []:
                if c.get("type") == "output_text" and c.get("text"):
                    return c["text"]
    return data.get("output_text") or ""


def rerank(
    query: str,
    candidates: list[dict[str, Any]],
    top_k: int,
    max_retries: int,
    model_uri: str,
) -> tuple[list[dict[str, Any]], bool]:
    """Реранжирует candidates по судейскому вердикту YandexGPT.

    Возвращает (отсортированный top-K список, judge_used).
    Если судья не отработала — judge_used=False, возвращается исходный порядок.
    """
    n = len(candidates)
    if n == 0:
        return [], False
    if n == 1:
        return candidates[:top_k], False

    user_prompt = prompt_mod.build_user_prompt(query, candidates)
    system_prompt = prompt_mod.SYSTEM_JUDGE

    last_error: str | None = None
    for attempt in range(max_retries + 1):
        try:
            raw = _call_yandexgpt(system_prompt, user_prompt, model_uri)
            ranking = parse_ranking(raw, n)
            if ranking is not None:
                ordered = [candidates[i - 1] for i in ranking]
                print(f"JUDGE_OK attempt={attempt} ranking={ranking}")
                return ordered[:top_k], True
            last_error = f"parse_failed raw={raw[:200]!r}"
            print(f"JUDGE_PARSE_FAIL attempt={attempt} raw={raw[:200]!r}")
        except Exception as e:
            last_error = f"{type(e).__name__}: {e}"
            print(f"JUDGE_ERROR attempt={attempt} {last_error}")

        # Retry с усиленным промптом
        system_prompt = prompt_mod.SYSTEM_JUDGE_STRICT

    print(f"JUDGE_FALLBACK_PASSTHROUGH reason={last_error}")
    return candidates[:top_k], False
