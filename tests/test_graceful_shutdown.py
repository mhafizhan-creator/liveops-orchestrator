"""Tests for the bounded graceful drainer."""
import asyncio

from liveops.core.graceful_shutdown import GracefulDrainer


class FakePool:
    def __init__(self, result=True):
        self.result = result
        self.calls = 0

    async def drain(self, timeout=5.0):
        self.calls += 1
        return self.result


class FakeSink:
    def __init__(self):
        self.flushed = 0

    async def flush(self):
        self.flushed += 1


def test_drains_pool_then_flushes_sink():
    pool, sink = FakePool(), FakeSink()
    assert asyncio.run(GracefulDrainer(pool=pool, sink=sink).drain()) is True
    assert pool.calls == 1
    assert sink.flushed == 1


def test_reports_timeout_from_pool():
    assert asyncio.run(GracefulDrainer(pool=FakePool(result=False)).drain()) is False


def test_without_components_is_true():
    assert asyncio.run(GracefulDrainer().drain()) is True


def test_minimum_timeout_is_enforced():
    assert GracefulDrainer(max_drain_time_s=0.0).max_drain_time_s == 0.1
