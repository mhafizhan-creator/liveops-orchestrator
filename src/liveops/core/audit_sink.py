"""Pluggable audit sinks: partitioned JSONL (default) and Redis batch sink."""
from __future__ import annotations

import asyncio
import json
import os
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Union


class AuditSink(ABC):
    """Contract every audit destination implements."""

    def __init__(self, flush_interval_sec: float = 5.0, max_batch_size: int = 100) -> None:
        self.flush_interval_sec = flush_interval_sec
        self.max_batch_size = max_batch_size

    @abstractmethod
    async def append(self, record: dict[str, Any]) -> bool:
        """Persist one record; ``False`` means it was not written."""

    async def flush(self) -> bool:
        """Flush buffered records. Stateless sinks have nothing to do."""
        return True


class PartitionedJsonlSink(AuditSink):
    """Append-only JSONL, one file per worker and UTC day.

    Path shape: ``<logs_dir>/<YYYY-MM-DD>/<worker_id>.jsonl``. Appends are
    line-delimited JSON, safe for concurrent readers (`tail -f`, Logstash).
    """

    def __init__(
        self,
        logs_dir: Union[str, Path] = "logs/liveops",
        worker_id: Optional[str] = None,
    ) -> None:
        super().__init__(flush_interval_sec=10.0, max_batch_size=1)
        self.logs_dir = Path(logs_dir)
        self.worker_id = worker_id or f"worker-{os.getpid()}"

    @property
    def partition_path(self) -> Path:
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        return self.logs_dir / day / f"{self.worker_id}.jsonl"

    @property
    def partition_id(self) -> str:
        return str(self.partition_path)

    async def append(self, record: dict[str, Any]) -> bool:
        try:
            await asyncio.to_thread(self._write, self.partition_path, record)
        except OSError:
            return False
        return True

    @staticmethod
    def _write(path: Path, record: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")


class RedisAuditSink(AuditSink):
    """Batch audit records into a Redis list keyed by UTC day.

    Requires the optional ``redis`` extra::

        pip install "liveops-orchestrator[redis]"
    """

    def __init__(
        self,
        redis_url: str = "redis://localhost:6379",
        key_prefix: str = "liveops:",
        flush_interval_sec: float = 2.0,
        max_batch_size: int = 100,
    ) -> None:
        super().__init__(flush_interval_sec=flush_interval_sec, max_batch_size=max_batch_size)
        self.redis_url = redis_url
        self.key_prefix = key_prefix
        self._client: Any = None
        self._batch: list[dict[str, Any]] = []

    async def _ensure_client(self) -> Any:
        if self._client is not None:
            return self._client
        try:
            from redis.asyncio import Redis
        except ImportError as exc:  # optional dependency
            raise RuntimeError(
                "redis is not installed; pip install 'liveops-orchestrator[redis]'"
            ) from exc
        self._client = Redis.from_url(self.redis_url)
        return self._client

    async def append(self, record: dict[str, Any]) -> bool:
        self._batch.append(record)
        if len(self._batch) >= self.max_batch_size:
            return await self.flush()
        return True

    async def flush(self) -> bool:
        if not self._batch:
            return True
        client = await self._ensure_client()
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        key = f"{self.key_prefix}audit:{day}"
        payload = [json.dumps(record, ensure_ascii=False, default=str) for record in self._batch]
        await client.rpush(key, *payload)
        self._batch.clear()
        return True


__all__ = ["AuditSink", "PartitionedJsonlSink", "RedisAuditSink"]
