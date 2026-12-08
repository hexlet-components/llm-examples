"""Конфигурация CF reranker: всё читается из env vars.

Список search_index_id НЕ задаётся явно — CF сама обнаруживает индексы
через sdk.search_indexes.list() с фильтром по labels.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env(name: str, default: str) -> str:
    val = os.environ.get(name)
    return val if val is not None and val != "" else default


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class Config:
    folder_id: str
    label_key: str
    label_value: str
    discovery_refresh_sec: float
    top_k_per_index: int
    top_k_final: int
    llm_model_uri: str
    judge_max_retries: int
    debug_discovery_only: bool


def load() -> Config:
    folder_id = _env("YC_FOLDER_ID", "")
    if not folder_id:
        raise RuntimeError("YC_FOLDER_ID env var is required")

    label_key = _env("SEARCH_INDEX_LABEL_KEY", "reranker")
    label_value = _env("SEARCH_INDEX_LABEL_VALUE", "true")

    model_uri = _env(
        "LLM_MODEL_URI",
        f"gpt://{folder_id}/yandexgpt",
    )

    return Config(
        folder_id=folder_id,
        label_key=label_key,
        label_value=label_value,
        discovery_refresh_sec=_env_float("DISCOVERY_REFRESH_SEC", 300.0),
        top_k_per_index=_env_int("TOP_K_PER_INDEX", 3),
        top_k_final=_env_int("TOP_K_FINAL", 5),
        llm_model_uri=model_uri,
        judge_max_retries=_env_int("JUDGE_MAX_RETRIES", 2),
        debug_discovery_only=os.environ.get("DEBUG_DISCOVERY_ONLY", "").lower()
        in ("1", "true", "yes"),
    )
