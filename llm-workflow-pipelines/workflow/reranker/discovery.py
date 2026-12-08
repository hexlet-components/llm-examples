"""Обнаружение AI Search индексов по labels.

CF НЕ хранит список search_index_id явно — она сама находит индексы
с нужной меткой через sdk.search_indexes.list() и фильтрацией на стороне
клиента. Добавление нового источника знаний = создание индекса с меткой
`reranker=true`, без правок кода или env.

IAM-токен для SDK берётся из metadata service (как в telegram_poller.py:67-70)
и прокидывается в SDK через env var `YC_IAM_TOKEN` — без этого SDK попытается
использовать YC CLI, которого в CF runtime нет.
"""

from __future__ import annotations

import json
import os
import time
import urllib.request
from typing import Any

from yandex_ai_studio_sdk import AIStudio

METADATA_URL = "http://169.254.169.254/computeMetadata/v1/instance/service-accounts/default/token"

_cache: list[str] | None = None
_cache_ts: float = 0.0
_iam_token: str | None = None
_iam_token_ts: float = 0.0
_IAM_TTL = 240.0


def _get_iam_token() -> str:
    global _iam_token, _iam_token_ts
    now = time.time()
    if _iam_token is not None and (now - _iam_token_ts) < _IAM_TTL:
        return _iam_token

    req = urllib.request.Request(METADATA_URL, headers={"Metadata-Flavor": "Google"})
    with urllib.request.urlopen(req, timeout=5) as r:
        data = json.loads(r.read())
    _iam_token = data["access_token"]
    _iam_token_ts = now
    return _iam_token


def discover_indexes(
    folder_id: str,
    label_key: str,
    label_value: str,
    refresh_after: float,
) -> list[dict[str, Any]]:
    """Возвращает список словарей {id, name, labels} для индексов с нужной меткой.

    Сравнение значений — case-insensitive (true/True/TRUE все подходят).
    """
    global _cache, _cache_ts
    now = time.time()
    if _cache is not None and (now - _cache_ts) < refresh_after:
        return _cache

    iam_token = _get_iam_token()
    os.environ["YC_IAM_TOKEN"] = iam_token

    sdk = AIStudio(folder_id=folder_id)

    target_value = str(label_value).lower()
    matched: list[dict[str, Any]] = []
    try:
        for idx in sdk.search_indexes.list():
            labels = idx.labels or {}
            actual = str(labels.get(label_key, "")).lower()
            if actual == target_value:
                matched.append({
                    "id": idx.id,
                    "name": idx.name,
                    "labels": labels,
                })
    except Exception as e:
        print(f"DISCOVERY_ERROR {type(e).__name__}: {e}")
        if _cache is not None:
            print("DISCOVERY_FALLBACK_CACHE")
            return _cache
        raise

    if not matched:
        print(f"DISCOVERY_EMPTY label={label_key}={label_value} folder={folder_id}")
    else:
        ids = [m["id"] for m in matched]
        print(f"DISCOVERY_OK found={len(matched)} ids={ids}")

    _cache = matched
    _cache_ts = now
    return matched


def reset_cache_for_tests() -> None:
    """Сброс кэша — используется только в юнит-тестах."""
    global _cache, _cache_ts
    _cache = None
    _cache_ts = 0.0
