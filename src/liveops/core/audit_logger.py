"""Structured audit-sink lifecycle logging with a stdlib fallback."""
from __future__ import annotations

import logging
from typing import Any, Optional

try:  # structlog is optional; stdlib logging keeps this module dependency-free
    import structlog

    _BASE: Any = structlog.get_logger("liveops.audit")
except ImportError:  # pragma: no cover - exercised only without structlog
    structlog = None  # type: ignore[assignment]
    _BASE = logging.getLogger("liveops.audit")


class AuditSinkLogger:
    """Thin wrapper that emits one structured event per sink lifecycle change."""

    def __init__(self, logger_instance: Optional[Any] = None) -> None:
        self.logger = logger_instance if logger_instance is not None else _BASE
        self.log("audit_sink_loaded", event_type="module_init")

    def log(self, event: str, **fields: Any) -> None:
        try:
            self.logger.info(event, **fields)
        except Exception:  # a stdlib logger rejects kwargs
            logging.getLogger("liveops.audit").info("%s %s", event, fields)

    def flush(self, records: int, elapsed_ms: float, error: Optional[str] = None) -> None:
        self.log("audit_flush", records=records, elapsed_ms=round(elapsed_ms, 2), error=error)

    def violation(self, interval_s: float, observed_s: float) -> None:
        self.log(
            "audit_flush_violation",
            interval_s=interval_s,
            observed_s=round(observed_s, 2),
        )
