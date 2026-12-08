"""Retrieval: параллельный опрос AI Search индексов через Responses API.

Используем Responses API с tool type="file_search" и vector_store_ids —
Yandex отдаёт RAW-чанки с relevance score в output[*].type="file_search_call".
Это лучше чем tool type="search_index", который отдаёт ответ модели
(не сырые чанки) и не годится для реранжирования.

Параллельность: ThreadPoolExecutor (urllib блокирующий, потоки дают реальный
I/O concurrency без новых зависимостей).
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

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


def _extract_chunks(data: dict[str, Any], index_id: str) -> list[dict[str, str]]:
    """Извлекает чанки из ответа Responses API.

    Основной формат (tool type="file_search"):
      output[*].type == "file_search_call"
        .results[] = {file_id, filename, score, text}

    Fallback для старого search_index tool и message-only ответов оставлен
    на случай если Yandex сменит схему.
    """
    chunks: list[dict[str, str]] = []

    for item in data.get("output", []) or []:
        item_type = item.get("type", "")

        # Основной путь: file_search_call с raw chunks
        if item_type == "file_search_call":
            for r in item.get("results", []) or []:
                text = r.get("text") or ""
                if not text:
                    continue
                chunk = {"text": text, "source_index": index_id}
                if r.get("filename"):
                    chunk["filename"] = r["filename"]
                if r.get("score") is not None:
                    chunk["score"] = r["score"]
                if r.get("file_id"):
                    chunk["file_id"] = r["file_id"]
                chunks.append(chunk)

        # Legacy: search_index tool (через контент message)
        if item_type in ("retrieval", "retrieval_info"):
            for c in item.get("content", []) or []:
                text = c.get("text") or c.get("content") or ""
                if text:
                    chunks.append({"text": text, "source_index": index_id})

    return chunks


def _query_one_index(
    query: str,
    index_id: str,
    top_k: int,
    folder_id: str,
    debug: bool,
) -> list[dict[str, str]]:
    iam_token = _get_iam_token()
    payload = json.dumps({
        "model": f"gpt://{folder_id}/yandexgpt",
        "input": [{"role": "user", "content": query}],
        "tools": [{
            "type": "file_search",
            "vector_store_ids": [index_id],
            "max_num_results": top_k,
        }],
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
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            data = json.loads(r.read())
    except Exception as e:
        print(f"RETRIEVAL_ERROR index={index_id} {type(e).__name__}: {e}")
        return []

    if debug:
        print(f"RETRIEVAL_DEBUG index={index_id} payload_keys={list(data.keys())} "
              f"output_len={len(data.get('output', []))}")
        print(f"  raw={json.dumps(data, ensure_ascii=False)[:1500]}")

    chunks = _extract_chunks(data, index_id)
    for c in chunks:
        c["text"] = c["text"][:2000]
    print(f"RETRIEVAL_OK index={index_id} chunks={len(chunks)}")
    return chunks


def retrieve_from_indexes(
    query: str,
    index_ids: list[str],
    top_k_per_index: int,
    folder_id: str,
    debug: bool = False,
) -> list[dict[str, Any]]:
    """Параллельно опрашивает все индексы, возвращает дедуплицированный список.

    Каждый элемент: {"text", "source_index", "hash"}.
    Dedup по sha1(text[:500]) — одинаковые чанки из разных индексов не дублируем.
    """
    if not index_ids:
        return []

    max_workers = min(len(index_ids), 8)
    all_chunks: list[dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_query_one_index, query, idx, top_k_per_index, folder_id, debug): idx
            for idx in index_ids
        }
        for fut in as_completed(futures):
            idx = futures[fut]
            try:
                all_chunks.extend(fut.result())
            except Exception as e:
                print(f"RETRIEVAL_WORKER_ERROR index={idx} {type(e).__name__}: {e}")

    seen: set[str] = set()
    deduped: list[dict[str, Any]] = []
    for c in all_chunks:
        h = hashlib.sha1(c["text"][:500].encode("utf-8")).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        c["hash"] = h
        deduped.append(c)

    print(f"RETRIEVAL_TOTAL raw={len(all_chunks)} deduped={len(deduped)}")
    return deduped
