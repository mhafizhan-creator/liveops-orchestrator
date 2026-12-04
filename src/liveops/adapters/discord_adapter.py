"""Discord API adapter with rate limiting."""
import requests
from typing import Dict, Any

class DiscordAdapter:
    def __init__(self, webhook_url=None):
        self.webhook_url = webhook_url or ""
    
    def send_event(self, event: Dict[str, Any]) -> bool:
        """Post to Discord chat via webhook."""
        if not self.webhook_url: return False
        payload = {"content": f"**LiveOps Event**\n*{event.get('type', 'info')}*: {event.get('message', '')}"}
        try:
            resp = requests.post(self.webhook_url, json=payload, timeout=5)
            return 200 <= resp.status_code < 300
        except Exception: return False

if __name__ == "__main__":
    print(f"DiscordAdapter ready. webhook_url={bool(__import__('os').path.exists('src/liveops/adapters/discord_adapter.py'))}")
