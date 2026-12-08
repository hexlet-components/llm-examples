"""Telegram-бот как Cloud Function: webhook Telegram → Responses API AI Studio.

Поток:
  Telegram ─webhook─► API Gateway ─► bot.py (CF) ─► Responses API ─► ответ в Telegram

Использует Responses API (новый, после 2026-01-26). Старый Assistant API
(`assistant-api.cloud.yandex.net/assistant/v1/threads`) — deprecated и DNS не резолвится из CF.

IAM-токен берётся из metadata service (свежий, от SA функции).
"""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

FOLDER_ID = os.environ["YC_FOLDER_ID"]
TG_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]

RESPONSES_API = "https://rest-assistant.api.cloud.yandex.net/v1/responses"
METADATA_URL = "http://169.254.169.254/computeMetadata/v1/instance/service-accounts/default/token"
MODEL_URI = f"gpt://{FOLDER_ID}/yandexgpt"
INSTRUCTIONS = (
    "Ты — Help Desk-агент. Отвечаешь на обращения сотрудников кратко по делу. "
    "Если не знаешь ответ — честно скажи и предложи создать тикет."
)


def _get_iam_token() -> str:
    req = urllib.request.Request(METADATA_URL, headers={"Metadata-Flavor": "Google"})
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.loads(r.read())["access_token"]


def _tg_send(chat_id: int, text: str) -> None:
    """sendMessage через GET (query params). POST блокируется YC egress к Telegram."""
    import urllib.parse
    params = urllib.parse.urlencode({"chat_id": chat_id, "text": text})
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage?{params}"
    req = urllib.request.Request(url, method="GET")
    urllib.request.urlopen(req, timeout=30).read()


def _ask_agent(user_text: str) -> str:
    """Запрос к Responses API. Возвращает текст ответа."""
    iam_token = _get_iam_token()
    payload = json.dumps({
        "model": MODEL_URI,
        "input": [{"role": "user", "content": user_text}],
        "instructions": INSTRUCTIONS,
    }).encode("utf-8")
    req = urllib.request.Request(
        RESPONSES_API,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {iam_token}",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read())
    # Навигация: output[0].content[*].text где type=output_text
    for item in data.get("output", []):
        for c in item.get("content", []):
            if c.get("type") == "output_text" and c.get("text"):
                return c["text"]
    # OpenAI-стиль: output_text на верхнем уровне
    if data.get("output_text"):
        return data["output_text"]
    return "(пустой ответ)"


def handle(event: dict[str, Any], context: Any) -> dict[str, Any]:
    body = event.get("body") or "{}"
    if isinstance(body, (bytes, bytearray)):
        body = body.decode("utf-8")

    try:
        update = json.loads(body) if body else {}
    except json.JSONDecodeError as e:
        return {"statusCode": 400, "body": json.dumps({"error": f"invalid json: {e}"})}

    msg = update.get("message") or {}
    chat_id = msg.get("chat", {}).get("id") if isinstance(msg.get("chat"), dict) else None
    user_text = msg.get("text")

    if not chat_id or not user_text:
        return {"statusCode": 200, "body": "{}"}

    try:
        answer = _ask_agent(user_text)
    except Exception as e:
        answer = f"⚠️ Агент недоступен: {type(e).__name__}: {e}"

    try:
        _tg_send(chat_id, answer)
    except Exception as e:
        print(f"TG_SEND_ERROR={type(e).__name__}: {e}")
    return {"statusCode": 200, "body": "{}"}
