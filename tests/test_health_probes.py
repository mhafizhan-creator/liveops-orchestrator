"""Tests for the worker pool health surface."""
import asyncio

from liveops.core.health_probes import WorkerPoolHealth
from liveops.core.multi_worker_pool import IngestEvent, WorkerPool


class FakeSink:
    def __init__(self):
        self.flushed = 0

    async def flush(self):
        self.flushed += 1


async def _noop(event, worker_id):
    return None


def test_snapshot_reflects_running_pool():
    async def scenario():
        pool = WorkerPool(processor=_noop, max_workers=2)
        await pool.start()
        sink = FakeSink()
        health = WorkerPoolHealth(pool, sink)
        snap = health.snapshot()
        await pool.submit(IngestEvent(id="1"))
        await pool.drain(2.0)
        health.mark_draining(True)
        draining = health.snapshot()
        flushed_ok = await health.flush_audit_sink()
        await pool.stop()
        return pool, health, snap, draining, flushed_ok, sink

    pool, health, snap, draining, flushed_ok, sink = asyncio.run(scenario())

    assert snap["active_workers"] == 2
    assert snap["healthy"] is True
    assert snap["flush_audit_sink"] == "idle"
    assert draining["flush_audit_sink"] == "draining"
    assert health.processed == 1
    assert flushed_ok is True
    assert sink.flushed == 1
    assert health.is_healthy is False  # stopped pool is not healthy


def test_health_without_sink_is_true():
    assert asyncio.run(WorkerPoolHealth(pool=None).flush_audit_sink()) is True
