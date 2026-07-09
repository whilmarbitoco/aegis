"""Outbound delivery for AEGIS briefings (Telegram / stdout)."""
from __future__ import annotations

import httpx

from aegis.config import Config


def deliver(config: Config, channel: str, text: str) -> dict:
    if channel == "stdout":
        print(text)
        return {"channel": "stdout", "delivered": True}
    if channel == "telegram":
        if not config.telegram_bot_token:
            return {"channel": "telegram", "delivered": False, "reason": "no TELEGRAM_BOT_TOKEN configured"}
        url = f"https://api.telegram.org/bot{config.telegram_bot_token}/sendMessage"
        resp = httpx.post(url, json={"chat_id": config.telegram_chat_id, "text": text}, timeout=15)
        ok = resp.status_code == 200
        return {"channel": "telegram", "delivered": ok, "status": resp.status_code}
    return {"channel": channel, "delivered": False, "reason": "unknown channel"}
