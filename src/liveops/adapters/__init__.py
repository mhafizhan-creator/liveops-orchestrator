"""Platform connectors for Discord and Slack."""
from .base import AuditLog, BaseAdapter, DeliveryResult
from .discord_adapter import DiscordAdapter
from .email_adapter import EmailAdapter
from .slack_adapter import SlackAdapter
from .telegram_adapter import TelegramAdapter

__all__ = [
    "AuditLog",
    "BaseAdapter",
    "DeliveryResult",
    "DiscordAdapter",
    "EmailAdapter",
    "SlackAdapter",
    "TelegramAdapter",
]
