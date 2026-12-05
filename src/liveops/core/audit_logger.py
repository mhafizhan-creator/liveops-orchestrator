"""Structured observability for audit sink lifecycle events."""
import structlog
from typing import Optional

logger = structlog.get_logger()


class AuditSinkLogger:
    """Thin wrapper around structlog for flush metrics and errors."""
    def __init__(self, logger_instance):
        self.logger = logger_instance
        if hasattr(self.logger, "debug"):
            self.logger.debug("audit_sink_loaded", event_type="module_init")
