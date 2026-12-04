"""Slack Webhooks adapter."""
import requests
from typing import Dict, Any

class SlackAdapter:
    def __init__(self, webhook_url=None):
        self.webhook_url = webhook_url or ""
    
    def send_event(self, event: Dict[str, Any]) -> bool:
        """Send event via Slack Incoming Webhook."""
        if not self.webhook_url: return False
        payload = {"text": f"**LiveOps** *{event.get('type', 'info')}*: {event.get('message', '')}"}
        try:
            resp = requests.post(self.webhook_url, json=payload, timeout=5)
            return 200 <= resp.status_code < 300
        except Exception: return False

if __name__ == "__main__":
    print(f"SlackAdapter ready")
