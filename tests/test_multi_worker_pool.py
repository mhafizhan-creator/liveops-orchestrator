"""Behavioural tests for the async worker pool."""
import asyncio
import time

from liveops.core.multi_worker_pool import IngestEvent, PoisonPill, WorkerPool


def run(coro):
    return asyncio.run(coro)


def test_pool_processes_submitted_events():
    seen = []

    async def processor(event, worker_id):
        seen.append((event.id, worker_id))

    async def scenario():
        pool = WorkerPool(processor=processor, max_workers=2)
        await pool.start()
        assert await pool.submit(IngestEvent(id="a", payload={"x": 1}))
        assert await pool.submit(IngestEvent(id="b"))
        assert await pool.drain(timeout=2.0)
        assert pool.queue_depth == 0
        await pool.stop()
        return pool

    pool = run(scenario())
    assert sorted(entry[0] for entry in seen) == ["a", "b"]
    assert pool.processed == 2
    assert pool.active_workers == 0


def test_submit_rejected_before_start():
    assert run(WorkerPool().submit(IngestEvent(id="x"))) is False


def test_expired_event_rejected():
    async def scenario():
        pool = WorkerPool(processor=None, max_workers=1)
        await pool.start()
        try:
            expired = IngestEvent(id="old", expires_at=time.monotonic() - 1)
            assert await pool.submit(expired) is False
        finally:
            await pool.stop()

    run(scenario())


def test_backpressure_rejects_when_queue_full():
    async def scenario():
        gate = asyncio.Event()

        async def processor(event, worker_id):
            await gate.wait()

        pool = WorkerPool(processor=processor, max_workers=1, queue_maxsize=1)
        await pool.start()
        assert await pool.submit(IngestEvent(id="1"))
        await asyncio.sleep(0.05)  # let the worker pick the first event up
        assert await pool.submit(IngestEvent(id="2"))  # fills the queue
        assert await pool.submit(IngestEvent(id="3")) is False
        gate.set()
        await pool.stop(drain_timeout=2.0)
        assert pool.queue_depth == 0

    run(scenario())


def test_processor_failure_is_counted_not_fatal():
    async def processor(event, worker_id):
        raise RuntimeError("boom")

    async def scenario():
        pool = WorkerPool(processor=processor, max_workers=1)
        await pool.start()
        await pool.submit(IngestEvent(id="bad"))
        assert await pool.drain(2.0)
        await pool.stop()
        return pool

    pool = run(scenario())
    assert pool.failed == 1
    assert pool.processed == 0


def test_poison_pill_is_a_sentinel():
    assert PoisonPill() is not None
