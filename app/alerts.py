import json
import logging
import os
import threading
import time
import urllib.request

from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("intervia.alerts")

COOLDOWN_SECONDS = 600  # the same alert is sent at most once per 10 minutes
_last_sent: dict[str, float] = {}


def _send(message: str) -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        logger.info("Telegram is not configured, alert skipped: %s", message)
        return
    data = json.dumps({"chat_id": chat_id, "text": message}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    try:
        urllib.request.urlopen(req, timeout=10)
    except Exception as exc:
        logger.error("Failed to send Telegram alert: %s", type(exc).__name__)


def send_alert(key: str, message: str) -> None:
    now = time.time()
    if now - _last_sent.get(key, 0) < COOLDOWN_SECONDS:
        return
    _last_sent[key] = now
    logger.warning("ALERT: %s", message)
    threading.Thread(target=_send, args=(message,), daemon=True).start()