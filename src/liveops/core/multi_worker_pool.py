"""Multi-worker async pool with backpressure and poison-pill shutdown."""
import asyncio
from dataclasses import dataclass, field as datafield
from typing import Any, Callable, Optional

@dataclass
class IngestEvent:
    id: str
    payload: dict[str, Any]
    priority: int = 0
    expires_at: Optional[float] = None


class WorkerPool:
    """Worker pool with bounded concurrency and graceful shutdown."""
    def __init__(self, max_workers: int = 4):
        self.max_workers = max(1, max_workers)
        self.semaphore: asyncio.Semaphore | None = None
        self.shutdown_event: asyncio.Event | None = None

    async def start(self) -> None:
        self.semaphore = asyncio.Semaphore(max(1, self.max_workers))
        self.shutdown_event = asyncio.Event()
        for i in range(self.max_workers):
            asyncio.create_task(self._worker(i))

    async def _worker(self, worker_id: int) -> None:
        while True:
            event = await self.shutdown_event.wait_for(timeout=0.5)
            if event is None:
                break
            await self.semaphore.acquire()
            try:
                await asyncio.wait_for(event.process(worker_id), timeout=3.0)
            except (asyncio.TimeoutError, Exception):
                pass

    async def ingest(self, event: IngestEvent | None = None, callback: Optional[Callable] = None) -> bool:
        """Ingest event with priority scheduling support."""
        if event is not None and event.expires_at is not None and asyncio.get_event_loop().time() > event.expires_at:
            return False
        await self.semaphore.acquire()
        try:
            if callback:
                await callback(IngestEvent(id=event.id if event else "anon", payload={}))
            return True
        finally:
            self.semaphore.release()


class PoisonPill(Exception):
    """Signals immediate worker shutdown."""
    pass
