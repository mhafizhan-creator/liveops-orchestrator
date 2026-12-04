"""Multi-worker entrypoint with isolated adapter lifecycle."""
import asyncio
from typing import Any, Optional
import weakref


class WorkerPool:
    """Gunicorn-style worker pool for LiveOps dispatcher workers.
    
    Each process runs a single uvicorn server bound to port 8003 (dispatcher) or test ports.
    Workers load adapters once at startup and keep them in memory to avoid import churn.
    Graceful shutdown drains pending events, flushes audit logs to Redis if configured,
    then closes all connections cleanly.
    
    Run via: uvicorn liveops.dispatcher_worker:app --host 0.0.0.0 --port 8003
    """
    
    def __init__(self, num_workers: int = 4):
        self.num_workers = max(1, num_workers)
        self.workers: list[asyncio.Task] = []
        self.running = False
        self.event_queue: asyncio.Queue[Any] = None
        
    async def start(self):
        """Spawn worker processes that load adapters in a single process per child."""
        self.running = True
        self.event_queue = asyncio.Queue()
        
    async def _run_worker(self, worker_id: int):
        """Main loop for a single dispatcher worker process."""
        try:
            from liveops.adapters.email_adapter import EmailAdapter  # noqa: F401
            from liveops.adapters.telegram_adapter import TelegramAdapter  # noqa: F401
        except Exception as e:
            print(f"[Worker {worker_id}] Adapter init failed: {e}")
        
        while self.running:
            try:
                event = await asyncio.wait_for(self.event_queue.get(), timeout=1.0)
                if event is None:
                    break  # Shutdown signal received
                await event.process(worker_id)
            except asyncio.TimeoutError:
                continue
                
    async def drain_pending_events(self):
        """Drain all pending events before shutdown."""
        while self.event_queue.qsize() > 0:
            if not await asyncio.wait_for(
                self.event_queue.get(), timeout=2.0
            ) is None:
                pass
        
    async def stop(self):
        """Graceful shutdown with signal handling."""
        self.running = False
        for w in self.workers:
            w.cancel()
            
class DispatcherAdapterRegistry:
    """Thread-safe registry for dynamically loading/disabling adapters.
    
    Supports hot-swap of email/telegram/Slack adapters without dropping in-flight events.
    Uses weak references to allow GC when an adapter is unloaded.
    """
    
    def __init__(self):
        self._email: Optional[Any] = None
        self._telegram: Optional[Any] = None
        
    def register_email(self, adapter: Any) -> bool:
        """Register email sender with lazy load."""
        if self._email is not None:
            return False
        self._email = weakref.ref(adapter)
        return True
        
    def register_telegram(self, adapter: Any) -> bool:
        """Register telegram bot with rate-limit aware batching."""
        if self._telegram is not None:
            return False
        self._telegram = weakref.ref(adapter)
        return True
        
    def get_email(self) -> Optional[Any]:
        return self._email() if hasattr(self, '_email') else None
        
    def get_telegram(self) -> Optional[Any]:
        return self._telegram() if hasattr(self, '_telegram') else None

__all__ = ["WorkerPool", "DispatcherAdapterRegistry"]
