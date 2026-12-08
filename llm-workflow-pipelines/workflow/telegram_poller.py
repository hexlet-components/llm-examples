"""Telegram-бот в pull-режиме: poller CF.

Вместо webhook (Telegram → YC gateway, который не доходит) — этот CF сам
забирает обновления через getUpdates и обрабатывает их.

Запускать по таймеру (раз в минуту) через yc serverless trigger create timer.
Вручную для теста: yc serverless function call telegram-poller.

Контракт: на вход ничего не получает, возвращает {"processed": N, "errors": M}.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

TG_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
FOLDER_ID = os.environ["YC_FOLDER_ID"]

TG_BASE = f"https://api.telegram.org/bot{TG_TOKEN}"
RESPONSES_API = "https://rest-assistant.api.cloud.yandex.net/v1/responses"
METADATA_URL = "http://169.254.169.254/computeMetadata/v1/instance/service-accounts/default/token"
MODEL_URI = f"gpt://{FOLDER_ID}/yandexgpt"
MCP_SERVER_URL = os.environ["MCP_SERVER_URL"]
# Search indexes создаются через `yandex-ai-studio vector-stores local ...` или UI AI Studio.
# Список IDs — через yandex_ai_studio_sdk.AIStudio().search_indexes.list()
SEARCH_INDEX_IDS = [
    s.strip() for s in os.environ["SEARCH_INDEX_IDS"].split(",") if s.strip()
]
INSTRUCTIONS = (
    "Ты — Help Desk-агент. Перед ответом ВСЕГДА обращайся к базе знаний через file_search tool. "
    "Если нашёл ответ — отвечай кратко, со ссылкой на документ. Если ответа в базе нет — честно скажи и предложи создать тикет через инструмент create-ticket. "
    "Если пользователь спрашивает про свои ранее созданные заявки — вызови list-my-tickets. "
    "После своего ответа на тикет вызывай append-message с role=agent, чтобы сохранить историю диалога. "
    f"Идентификатор пользователя для инструментов — это его Telegram chat id (число)."
)


def _tg_get_updates(offset: int | None = None, timeout: int = 0, limit: int = 30) -> list[dict]:
    params = {"timeout": timeout, "limit": limit}
    if offset is not None:
        params["offset"] = offset
    url = f"{TG_BASE}/getUpdates?" + "&".join(f"{k}={v}" for k, v in params.items())
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=timeout + 10) as r:
        data = json.loads(r.read())
    if not data.get("ok"):
        raise RuntimeError(f"getUpdates failed: {data}")
    return data.get("result", [])


def _tg_send(chat_id: int, text: str) -> None:
    """sendMessage через GET (query params). POST блокируется YC egress к Telegram."""
    import urllib.parse
    params = urllib.parse.urlencode({"chat_id": chat_id, "text": text})
    url = f"{TG_BASE}/sendMessage?{params}"
    req = urllib.request.Request(url, method="GET")
    urllib.request.urlopen(req, timeout=30).read()


def _tg_confirm(update_id: int) -> None:
    url = f"{TG_BASE}/getUpdates?offset={update_id + 1}&limit=1"
    req = urllib.request.Request(url)
    urllib.request.urlopen(req, timeout=10).read()


def _get_iam_token() -> str:
    req = urllib.request.Request(METADATA_URL, headers={"Metadata-Flavor": "Google"})
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.loads(r.read())["access_token"]


def _ask_agent(user_text: str, chat_id: int | None = None) -> str:
    iam_token = _get_iam_token()
    user_msg = user_text if chat_id is None else f"[chat_id={chat_id}] {user_text}"
    payload_dict = {
        "model": MODEL_URI,
        "input": [{"role": "user", "content": user_msg}],
        "instructions": INSTRUCTIONS,
        "tools": [
            {
                "type": "mcp",
                "server_label": "ydb-tickets",
                "server_url": MCP_SERVER_URL,
                "require_approval": "never",
            },
            {
                "type": "file_search",
                "vector_store_ids": [SEARCH_INDEX_IDS[0]],
            },
        ],
    }
    payload = json.dumps(payload_dict).encode("utf-8")
    print(f"REQUEST_PAYLOAD={json.dumps(payload_dict, ensure_ascii=False)[:1500]}")
    print(f"IAM_TOKEN_PREFIX={iam_token[:25] if iam_token else 'EMPTY'}...")
    print(f"RESPONSES_API_URL={RESPONSES_API}")
    req = urllib.request.Request(
        RESPONSES_API,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {iam_token}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:1000]
        print(f"RESPONSES_API_ERROR status={e.code} body={body}")
        raise
    # Логируем структуру output и все типы элементов
    out_items = data.get("output", [])
    print(f"OUTPUT_LEN={len(out_items)}")
    for i, item in enumerate(out_items):
        item_type = item.get("type", "?")
        if item_type == "message":
            for c in item.get("content", []):
                print(f"  [{i}] message.{c.get('type')}={c.get('text', c.get('input', ''))[:200]!r}")
        elif item_type == "mcp_call":
            print(f"  [{i}] mcp_call name={item.get('name')} args={json.dumps(item.get('arguments', {}), ensure_ascii=False)[:300]}")
            err = item.get("error")
            if err:
                print(f"      error={err}")
            out = item.get("output")
            if out:
                print(f"      output={json.dumps(out, ensure_ascii=False)[:300]}")
        else:
            print(f"  [{i}] type={item_type} keys={list(item.keys())}")
    for item in out_items:
        if item.get("type") == "message":
            for c in item.get("content", []):
                if c.get("type") == "output_text" and c.get("text"):
                    return c["text"]
    if data.get("output_text"):
        return data["output_text"]
    return "(пустой ответ)"


def handle(event: dict[str, Any], context: Any) -> dict[str, Any]:
    processed = 0
    errors = 0

    print("=== poller start ===")
    updates = _tg_get_updates()
    print(f"GOT_UPDATES={len(updates)}")

    for upd in updates:
        update_id = upd.get("update_id", 0)
        msg = upd.get("message") or {}
        chat_id = msg.get("chat", {}).get("id") if isinstance(msg.get("chat"), dict) else None
        user_text = msg.get("text")

        print(f"UPDATE id={update_id} chat_id={chat_id} text={user_text!r}")

        if not chat_id or not user_text:
            _tg_confirm(update_id)
            continue

        try:
            answer = _ask_agent(user_text, chat_id)
            print(f"AGENT_OK len={len(answer)} text={answer!r}")
            _tg_send(chat_id, answer)
            print(f"SEND_OK chat_id={chat_id}")
            processed += 1
        except Exception as e:
            print(f"ERROR update={update_id}: {type(e).__name__}: {e}")
            try:
                _tg_send(chat_id, f"⚠️ Ошибка: {type(e).__name__}: {e}")
            except Exception:
                pass
            errors += 1

        _tg_confirm(update_id)

    print(f"=== poller end: processed={processed} errors={errors} ===")
    return {
        "statusCode": 200,
        "body": json.dumps({"processed": processed, "errors": errors, "total": len(updates)}),
    }
