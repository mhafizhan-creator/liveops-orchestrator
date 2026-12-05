"""Health probe surface for the worker pool and its audit sink."""
from __future__ import annotations

from typing import Any, Optional


class WorkerPoolHealth:
    """Read-only health snapshot over a :class:`WorkerPool`.

    ``snapshot()`` is the payload served by ``GET /worker-health`` and scraped by
    the Prometheus exporter, so its shape is part of the public contract.
    """

    def __init__(self, pool: Any, sink: Optional[Any] = None) -> None:
        self._pool = pool
        self._sink = sink
        self._draining = False

    @property
    def is_healthy(self) -> bool:
        return bool(getattr(self._pool, "running", False)) and self.active_workers > 0

    @property
    def active_workers(self) -> int:
        return int(getattr(self._pool, "active_workers", 0) or 0)

    @property
    def queue_depth(self) -> int:
        return int(getattr(self._pool, "queue_depth", 0) or 0)

    @property
    def processed(self) -> int:
        return int(getattr(self._pool, "processed", 0) or 0)

    @property
    def failed(self) -> int:
        return int(getattr(self._pool, "failed", 0) or 0)

    def mark_draining(self, draining: bool) -> None:
        self._draining = draining

    async def flush_audit_sink(self) -> bool:
        """Flush the sink if one was attached; ``True`` when there is nothing to do."""
        flush = getattr(self._sink, "flush", None)
        if flush is None:
            return True
        await flush()
        return True

    def snapshot(self) -> dict[str, Any]:
        return {
            "healthy": self.is_healthy,
            "active_workers": self.active_workers,
            "queue_depth": self.queue_depth,
            "processed": self.processed,
            "failed": self.failed,
            "flush_audit_sink": "draining" if self._draining else "idle",
        }
