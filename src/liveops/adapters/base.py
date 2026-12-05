"""Adapter contract shared by every platform connector."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class DeliveryResult:
    """Outcome of one dispatch attempt."""

    platform: str = "email"
    ok: bool = False
    status: str | int = 0
    latency_ms: float = 0.01
    detail: str = ""


@dataclass(slots=True)
class AuditLog:
    """Append-only JSONL audit trail.

    One line per dispatch attempt: platform, ok, status, latency, detail.
    """

    path: Path
    entries: list[dict[str, Any]] = field(default_factory=list)

    def record(self, result: DeliveryResult) -> None:
        row = {
            "ts": time.time(),
            "platform": result.platform,
            "ok": result.ok,
            "status": result.status,
            "latency_ms": round(result.latency_ms, 2),
            "detail": result.detail,
        }
        self.entries.append(row)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row) + "\n")


class BaseAdapter:
    """Minimal adapter interface: subclasses implement send_event."""

    platform = "base"

    def __init__(self, webhook_url: str = "") -> None:
        self.webhook_url = webhook_url or ""

    @property
    def configured(self) -> bool:
        return bool(self.webhook_url or getattr(self, "token", None))

    def send_event(self, event: dict[str, Any]) -> DeliveryResult:
        raise NotImplementedError

    def _result(self, ok: bool, status: str, started: float, detail: str = "") -> DeliveryResult:
        return DeliveryResult(
            platform=self.platform,
            ok=ok,
            status=status,
            latency_ms=(time.perf_counter() - started) * 1000,
            detail=detail,
        )
