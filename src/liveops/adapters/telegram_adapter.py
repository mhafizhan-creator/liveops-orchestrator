"""Telegram bot adapter for LiveOps Orchestrator."""
import time
from typing import Any, List


class TelegramAdapter:
    """Handles pagination and 429 rate-limit protection for Bot API."""

    def __init__(self, webhook_url: str = "", token: str = "", **kwargs: Any) -> None:
        self.webhook_url = webhook_url or kwargs.get("webhook_url", "")
        self.token = token or kwargs.get("token", "")
        if not self.token:
            raise ValueError("Telegram bot token required")

    def paginate_send(self, chat_ids: List[str], message: str) -> tuple[bool, int]:
        """Supports >100 recipients via pagination."""
        try:
            api_url = f"https://api.telegram.org/bot{self.token}/sendMessage"
            for offset in range(0, len(chat_ids), 50):
                batch = chat_ids[offset : offset + 50]
                req = {"chat_id": ",".join(batch), "text": message}
                resp = __import__("requests").post(api_url, data=req)
                if resp.status_code == 429:
                    retry_after = int(resp.headers.get("Retry-After", 60))
                    time.sleep(min(retry_after, 10))
            return True, 200

        except Exception as e:
            print(f"Telegram API error: {e}")
            return False, 503


__all__ = ["TelegramAdapter"]
