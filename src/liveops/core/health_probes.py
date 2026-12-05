"""Health probe surface for monitoring and observability."""
import threading
from typing import Optional

class WorkerPoolHealth:
    """Read-only health snapshot for the worker pool."""
    def __init__(self, pool):
        self._pool = pool
        self._stats_lock = threading.Lock()

    @property
    def is_healthy(self) -> bool:
        return self._pool.shutdown_event.is_set() or not self._pool.running

    @property
    def active_workers(self) -> Optional[int]:
        if not hasattr(self, "_worker_tasks"):
            return None
        try:
            with self._stats_lock:
                return len([t for t in self._worker_tasks if not t.done()])
        except Exception:
            return None

    @property
    def queue_depth(self) -> int:
        try:
            with self._stats_lock:
                return self.event_queue.qsize() if hasattr(self, "event_queue") else 0
        except Exception:
            return 0

    async def flush_audit_sink(self) -> None:
        from liveops.core.audit_sink import AuditSink
        if isinstance(self._pool, AuditSink):
            await self._pool.flush()

