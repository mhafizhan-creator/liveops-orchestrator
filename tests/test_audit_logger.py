"""Tests for the audit-sink lifecycle logger."""
from liveops.core.audit_logger import AuditSinkLogger


class Capture:
    def __init__(self):
        self.events = []

    def info(self, event, **fields):
        self.events.append((event, fields))


class StdlibOnly:
    """Mimics a stdlib logger: positional message only, no kwargs."""

    def info(self, message):
        return None


def test_logger_emits_lifecycle_events():
    capture = Capture()
    log = AuditSinkLogger(capture)
    log.flush(records=3, elapsed_ms=1.234)
    log.violation(interval_s=5, observed_s=9.876)

    names = [event for event, _ in capture.events]
    assert names == ["audit_sink_loaded", "audit_flush", "audit_flush_violation"]
    assert capture.events[1][1]["elapsed_ms"] == 1.23


def test_logger_falls_back_when_kwargs_rejected():
    log = AuditSinkLogger(StdlibOnly())
    log.flush(records=1, elapsed_ms=0.5)  # must not raise
