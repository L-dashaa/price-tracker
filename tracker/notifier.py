"""Send notifications when prices change.

Defaults to printing to the console. If Telegram credentials are present in the
environment, it also sends the alert to a Telegram chat — a common, free, and
easy-to-set-up channel that clients like.
"""

from __future__ import annotations

import logging
import os

import requests

from .storage import PriceChange

logger = logging.getLogger(__name__)


def _format_message(changes: list[PriceChange]) -> str:
    header = f"💰 {len(changes)} price change(s) detected:\n"
    body = "\n\n".join(str(c) for c in changes)
    return header + "\n" + body


def send_telegram(message: str) -> bool:
    """Send a message via Telegram bot. Returns True on success.

    Requires TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID env vars.
    """
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not (token and chat_id):
        logger.debug("Telegram not configured — skipping.")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        resp = requests.post(url, data={"chat_id": chat_id, "text": message}, timeout=10)
        resp.raise_for_status()
        logger.info("Telegram notification sent.")
        return True
    except requests.RequestException as exc:
        logger.error("Failed to send Telegram message: %s", exc)
        return False


def notify(changes: list[PriceChange]) -> None:
    """Notify about price changes through all configured channels."""
    if not changes:
        logger.info("No price changes — nothing to notify.")
        return

    message = _format_message(changes)
    print("\n" + message + "\n")  # always show in console
    send_telegram(message)        # also send to Telegram if configured
