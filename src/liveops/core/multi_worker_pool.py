"""Bounded async worker pool with backpressure and graceful drain."""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Optional

if False:  # TYPE_CHECKING for ruff without importing at runtime
    from .health_probes import WorkerPoolHealth  # noqa: F401

Processor = Callable[["IngestEvent", int], Awaitable[None]]


@dataclass(slots=True)
class IngestEvent:
    """One unit of work handed to the pool."""

    id: str
    payload: dict[str, Any] = field(default_factory=dict)
    priority: int = 0
    expires_at: Optional[float] = None  # time.monotonic() deadline


class PoisonPill:
    """Sentinel that tells a worker loop to exit."""


# Singleton health handler injected by WorkerPool at runtime.
_worker_health = None  # type: ignore


class WorkerPool:
    """Fixed-size consumer pool over a bounded queue.

    ``submit`` never blocks: a full queue returns ``False`` so callers can shed
    load instead of stalling the event loop. ``drain`` waits for in-flight work,
    ``stop`` drains then joins every worker with a hard timeout.
    """

    def __init__(
        self,
        processor: Optional[Processor] = None,
        max_workers: int = 4,
        queue_maxsize: int = 1000,
    ) -> None:
        self.processor = processor
        self.max_workers = max(1, int(max_workers))
        self.queue: asyncio.Queue[Any] = asyncio.Queue(maxsize=max(1, int(queue_maxsize)))
        self.processed = 0
        self.failed = 0
        self._workers: list[asyncio.Task[None]] = []
        self._running = False


    # -- state -----------------------------------------------------------
    @property
    def running(self) -> bool:
        return self._running

    @property
    def queue_depth(self) -> int:
        return self.queue.qsize()

    @property
    def active_workers(self) -> int:
        return sum(1 for task in self._workers if not task.done())

    # -- lifecycle -------------------------------------------------------
    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._workers = [
            asyncio.create_task(self._worker(i), name=f"liveops-worker-{i}")
            for i in range(self.max_workers)
        ]

    async def _worker(self, worker_id: int) -> None:
        while True:
            item = await self.queue.get()
            try:
                if isinstance(item, PoisonPill):
                    return
                if item.expires_at is not None and time.monotonic() > item.expires_at:
                    self.failed += 1
                    continue
                if self.processor is not None:
                    await self.processor(item, worker_id)
                self.processed += 1
            except asyncio.CancelledError:
                raise
            except Exception:  # a bad event must never kill its worker
                self.failed += 1
            finally:
                self.queue.task_done()

    async def submit(self, event: IngestEvent) -> bool:
        """Enqueue without blocking. ``False`` means rejected (full/stopped/expired)."""
        if not self._running:
            return False
        if event.expires_at is not None and time.monotonic() > event.expires_at:
            return False
        try:
            self.queue.put_nowait(event)
        except asyncio.QueueFull:
            return False
        return True

    async def drain(self, timeout: float = 5.0) -> bool:
        """Wait for the queue to empty. ``False`` means the deadline was hit."""
        if not self._running:
            return True
        try:
            await asyncio.wait_for(self.queue.join(), timeout=timeout)
        except asyncio.TimeoutError:
            return False
        return True

    # -- health probe ------------------------------------------------------
    @property
    def health_probe(self) -> "WorkerPoolHealth":
        """Singleton probe for this pool. Lazily created."""
        if not hasattr(self, "_probe"):
            from . import health_probes as hp  # noqa: F401

            self._probe = hp.WorkerPoolHealth(pool=self)
        return self._probe

    async def snapshot_health(self) -> dict[str, Any]:
        """Return Prometheus-scrappable snapshot. No imports needed at call time."""
        return self.health_probe.snapshot()



    # -- lifecycle -------------------------------------------------------
    async def stop(self, drain_timeout: float = 5.0) -> None:
        """Drain, then terminate every worker; a stuck worker is cancelled."""
        if not self._running:
            return
        await self.drain(drain_timeout)
        self._running = False
        for _ in self._workers:
            try:
                self.queue.put_nowait(PoisonPill())
            except asyncio.QueueFull:
                break
        try:
            await asyncio.wait_for(
                asyncio.gather(*self._workers, return_exceptions=True), timeout=2.0
            )
        except asyncio.TimeoutError:
            for task in self._workers:
                task.cancel()
            await asyncio.gather(*self._workers, return_exceptions=True)
        self._workers = []
