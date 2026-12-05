"""Dispatcher worker: FastAPI service wrapping the async worker pool."""
from __future__ import annotations

import os
import time
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from . import __version__
from .core.audit_sink import PartitionedJsonlSink
from .core.graceful_shutdown import GracefulDrainer
from .core.health_probes import WorkerPoolHealth
from .core.ingest_validator import IngestValidator
from .core.multi_worker_pool import IngestEvent, WorkerPool

MAX_WORKERS = int(os.environ.get("LIVEOPS_WORKERS", "4"))
QUEUE_MAX = int(os.environ.get("LIVEOPS_QUEUE_MAX", "1000"))
DEFAULT_AUDIT_DIR = os.environ.get("LIVEOPS_AUDIT_DIR", "logs/liveops")


class EventIn(BaseModel):
    """Wire format for ``POST /dispatch`` — mirrors ``schema/ingest.json``."""

    id: str = Field(min_length=1)
    payload: dict[str, Any] = Field(default_factory=dict)
    priority: int = 0


def _build_app() -> FastAPI:
    state: dict[str, Any] = {}

    async def process(event: IngestEvent, worker_id: int) -> None:
        await state["sink"].append(
            {
                "ts": time.time(),
                "worker": worker_id,
                "event_id": event.id,
                "priority": event.priority,
                "payload": event.payload,
            }
        )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        sink = PartitionedJsonlSink(logs_dir=os.environ.get("LIVEOPS_AUDIT_DIR", DEFAULT_AUDIT_DIR))
        pool = WorkerPool(
            processor=process,
            max_workers=int(os.environ.get("LIVEOPS_WORKERS", MAX_WORKERS)),
            queue_maxsize=int(os.environ.get("LIVEOPS_QUEUE_MAX", QUEUE_MAX)),
        )
        state.update(
            sink=sink,
            pool=pool,
            validator=IngestValidator(),
            health=WorkerPoolHealth(pool, sink),
        )
        await pool.start()
        try:
            yield
        finally:
            state["health"].mark_draining(True)
            await GracefulDrainer(pool=pool, sink=sink, max_drain_time_s=5.0).drain()
            await pool.stop()

    app = FastAPI(
        title="LiveOps Dispatcher",
        description="Queue-backed event dispatcher with health and drain endpoints.",
        version=__version__,
        lifespan=lifespan,
    )

    @app.get("/health")
    async def health() -> dict[str, Any]:
        snapshot = state["health"].snapshot()
        return {
            "status": "ok" if snapshot["healthy"] else "degraded",
            "service": "liveops-dispatcher",
            "version": __version__,
        }

    @app.get("/worker-health")
    async def worker_health() -> dict[str, Any]:
        return state["health"].snapshot()

    @app.post("/dispatch", status_code=202)
    async def dispatch(event: EventIn) -> dict[str, Any]:
        try:
            state["validator"].validate(event.model_dump())
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        accepted = await state["pool"].submit(
            IngestEvent(id=event.id, payload=event.payload, priority=event.priority)
        )
        if not accepted:
            raise HTTPException(status_code=429, detail="queue_full_or_pool_stopped")
        return {"accepted": True, "queue_depth": state["pool"].queue_depth}

    @app.post("/drain")
    async def drain() -> dict[str, Any]:
        drained = await GracefulDrainer(pool=state["pool"], sink=state["sink"]).drain()
        return {"drained": drained, "queue_depth": state["pool"].queue_depth}

    return app


app = _build_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("liveops.dispatcher_worker:app", host="0.0.0.0", port=8003)  # nosec B104 - container service
