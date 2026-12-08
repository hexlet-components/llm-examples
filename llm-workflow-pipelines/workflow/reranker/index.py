"""Cloud Function `reranker`: LLM-as-judge реранжирование результатов
из нескольких AI Search индексов.

Контракт:
  POST/JSON {"query": "...", "top_k": 5?}
  → 200 {"results": [...], "candidates": N, "discovered_indexes": M,
         "judge_used": bool}
  → 400 {"error": "missing query"}
  → 404 {"error": "no indexes found", "label": "..."}

Индексы НЕ передаются в запросе — CF сама находит их через
sdk.search_indexes.list() с фильтром по labels. См. discovery.py.

Вызов из Workflow: httpCall POST к публичному URL функции.
Локальный тест: yc serverless function invoke reranker --data '{...}''
"""

from __future__ import annotations

import json
import time
from typing import Any

from . import config as config_mod
from . import discovery
from . import judge
from . import retrieval


def _parse_body(event: dict[str, Any]) -> dict[str, Any]:
    raw = event.get("body")
    if raw is None:
        # yc serverless function invoke --data '{"...": "..."}' без HTTP-обёртки
        # может передать payload прямо в event
        if "query" in event:
            return event
        return {}
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode("utf-8")
    if not isinstance(raw, str):
        return raw if isinstance(raw, dict) else {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


def handle(event: dict[str, Any], context: Any) -> dict[str, Any]:
    started = time.time()
    print(f"=== reranker start === event_keys={list(event.keys())}")

    try:
        cfg = config_mod.load()
    except Exception as e:
        print(f"CONFIG_ERROR {type(e).__name__}: {e}")
        return {"statusCode": 500,
                "body": json.dumps({"error": "config_error", "detail": str(e)})}

    body = _parse_body(event)
    query = (body.get("query") or "").strip()
    top_k = body.get("top_k") or cfg.top_k_final

    if not query:
        return {"statusCode": 400,
                "body": json.dumps({"error": "missing query"})}

    print(f"QUERY={query!r} top_k={top_k}")

    # 1. Discovery — какие индексы с нужной меткой
    try:
        discovered = discovery.discover_indexes(
            folder_id=cfg.folder_id,
            label_key=cfg.label_key,
            label_value=cfg.label_value,
            refresh_after=cfg.discovery_refresh_sec,
        )
    except Exception as e:
        print(f"DISCOVERY_FATAL {type(e).__name__}: {e}")
        return {"statusCode": 500,
                "body": json.dumps({"error": "discovery_failed", "detail": str(e)})}

    if not discovered:
        return {"statusCode": 404,
                "body": json.dumps({
                    "error": "no indexes found",
                    "label": f"{cfg.label_key}={cfg.label_value}",
                    "folder_id": cfg.folder_id,
                })}

    # Debug-режим: только список найденных IDs (без траты токенов LLM)
    if cfg.debug_discovery_only:
        return {"statusCode": 200,
                "body": json.dumps({
                    "discovered_indexes": discovered,
                    "debug": True,
                })}

    index_ids = [d["id"] for d in discovered]

    # 2. Retrieval — параллельный опрос всех индексов
    candidates = retrieval.retrieve_from_indexes(
        query=query,
        index_ids=index_ids,
        top_k_per_index=cfg.top_k_per_index,
        folder_id=cfg.folder_id,
        debug=cfg.debug_discovery_only,
    )

    if not candidates:
        return {"statusCode": 200,
                "body": json.dumps({
                    "results": [],
                    "candidates": 0,
                    "discovered_indexes": len(index_ids),
                    "judge_used": False,
                    "elapsed_ms": int((time.time() - started) * 1000),
                })}

    # 3. Judge — LLM-as-judge реранжирование
    ranked, judge_used = judge.rerank(
        query=query,
        candidates=candidates,
        top_k=top_k,
        max_retries=cfg.judge_max_retries,
        model_uri=cfg.llm_model_uri,
    )

    # Убираем служебное поле hash из ответа
    for r in ranked:
        r.pop("hash", None)

    elapsed_ms = int((time.time() - started) * 1000)
    print(f"=== reranker end: ranked={len(ranked)} judge_used={judge_used} elapsed={elapsed_ms}ms ===")

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({
            "results": ranked,
            "candidates": len(candidates),
            "discovered_indexes": len(index_ids),
            "judge_used": judge_used,
            "elapsed_ms": elapsed_ms,
        }, ensure_ascii=False),
    }
