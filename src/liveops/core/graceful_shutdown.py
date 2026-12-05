"""Graceful shutdown and in-flight drain protocol."""
import asyncio
from typing import Optional


class GracefulDrainer:
    """Bounded drain + flush loop for production shutdown."""
    def __init__(self, max_drain_time_s: float = 5.0):
        self.max_drain_time_s = max_drain_time_s
