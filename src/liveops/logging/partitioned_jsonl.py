"""Async JSONL logging with per-day partition rotation.

Thin async wrapper over :class:`liveops.core.audit_sink.PartitionedJsonlSink`
so the writer logic lives in exactly one place.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from liveops.core.audit_sink import PartitionedJsonlSink


class AsyncJsonlLogger:
    """Append-only JSONL writer partitioned by UTC day and writer id."""

    def __init__(self, logs_dir: str = "logs/liveops", partition_id: Optional[str] = None) -> None:
        self.logs_dir = Path(logs_dir)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
        self.partition_id = partition_id or f"worker-{stamp}"
        self._sink = PartitionedJsonlSink(logs_dir=self.logs_dir, worker_id=self.partition_id)

    @property
    def current_path(self) -> str:
        return str(self._sink.partition_path)

    async def append(self, record: dict[str, Any]) -> bool:
        return await self._sink.append(record)

    async def flush_many(self, records: list[dict[str, Any]]) -> int:
        written = 0
        for record in records:
            if await self._sink.append(record):
                written += 1
        return written

    async def rotate_if_needed(self) -> bool:
        """No-op: partitions are date-scoped, so a new day yields a new file."""
        return False


__all__ = ["AsyncJsonlLogger"]
