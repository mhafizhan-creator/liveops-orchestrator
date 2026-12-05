"""Tests for audit sinks."""
import asyncio
import json

from liveops.core.audit_sink import PartitionedJsonlSink, RedisAuditSink


def test_partitioned_sink_appends_jsonl(tmp_path):
    sink = PartitionedJsonlSink(logs_dir=tmp_path, worker_id="worker-1")
    assert asyncio.run(sink.append({"event_id": "e1"})) is True
    assert asyncio.run(sink.append({"event_id": "e2"})) is True

    lines = sink.partition_path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["event_id"] for line in lines] == ["e1", "e2"]
    assert sink.partition_id.endswith("worker-1.jsonl")


def test_redis_sink_batches_until_flush(monkeypatch):
    sink = RedisAuditSink(max_batch_size=2)

    class FakeRedis:
        def __init__(self):
            self.pushed = []

        async def rpush(self, key, *values):
            self.pushed.append((key, values))

    fake = FakeRedis()

    async def fake_client():
        return fake

    monkeypatch.setattr(sink, "_ensure_client", fake_client)

    async def scenario():
        assert await sink.append({"a": 1}) is True
        assert await sink.append({"a": 2}) is True  # hits batch size, flushes
        return sink

    asyncio.run(scenario())
    assert len(fake.pushed) == 1
    key, values = fake.pushed[0]
    assert key.startswith("liveops:audit:")
    assert len(values) == 2


def test_redis_sink_flush_is_noop_when_empty(monkeypatch):
    sink = RedisAuditSink()

    async def fake_client():
        raise AssertionError("must not connect for an empty batch")

    monkeypatch.setattr(sink, "_ensure_client", fake_client)
    assert asyncio.run(sink.flush()) is True
