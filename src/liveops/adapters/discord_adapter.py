"""Discord connector: posts events through an incoming webhook."""
from __future__ import annotations

import time
from typing import Any

import requests

from .base import BaseAdapter, DeliveryResult


class DiscordAdapter(BaseAdapter):
    """Sends events to a Discord channel via webhook URL."""

    platform = "discord"

    def send_event(self, event: dict[str, Any]) -> DeliveryResult:
        started = time.perf_counter()
        if not self.configured:
            return self._result(False, "unconfigured", started, "no webhook_url")

        payload = {
            "content": (
                f"**LiveOps Event** [{event.get('level', 'info').upper()}]\n"
                f"*{event.get('type', 'notice')}*: {event.get('message', '')}"
            )
        }
        try:
            resp = requests.post(self.webhook_url, json=payload, timeout=5)
        except requests.RequestException as exc:
            return self._result(False, "error", started, str(exc))

        ok = 200 <= resp.status_code < 300
        return self._result(ok, "delivered" if ok else f"http_{resp.status_code}", started)
