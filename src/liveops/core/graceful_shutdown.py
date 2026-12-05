"""Graceful shutdown: bounded in-flight drain followed by a sink flush."""
from __future__ import annotations

import asyncio
from typing import Any, Optional


class GracefulDrainer:
    """Ordered shutdown helper: drain the pool, then flush the audit sink.

    Every step is bounded by ``max_drain_time_s`` so a stuck component cannot
    hold the process open indefinitely.
    """

    def __init__(
        self,
        pool: Optional[Any] = None,
        sink: Optional[Any] = None,
        max_drain_time_s: float = 5.0,
    ) -> None:
        self._pool = pool
        self._sink = sink
        self.max_drain_time_s = max(0.1, float(max_drain_time_s))

    async def drain(self) -> bool:
        """Return ``True`` only when both the pool and the sink finished in time."""
        drained = True
        if self._pool is not None:
            drain = getattr(self._pool, "drain", None)
            if drain is not None:
                try:
                    drained = bool(
                        await asyncio.wait_for(
                            drain(self.max_drain_time_s), timeout=self.max_drain_time_s
                        )
                    )
                except asyncio.TimeoutError:
                    drained = False

        if self._sink is not None:
            flush = getattr(self._sink, "flush", None)
            if flush is not None:
                try:
                    await asyncio.wait_for(flush(), timeout=self.max_drain_time_s)
                except asyncio.TimeoutError:
                    drained = False
        return drained
