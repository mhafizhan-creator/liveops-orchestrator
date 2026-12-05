"""Webhook verification: HMAC-SHA256 signatures, origin allow-list, sanitising."""
from __future__ import annotations

import hashlib
import hmac
import os
from typing import Any, Optional


def _secret() -> str:
    return os.environ.get("WEBHOOK_SECRET", "")


def allowed_hosts() -> frozenset[str]:
    raw = os.environ.get("WEBHOOK_ALLOWED_HOSTS", "")
    return frozenset(host.strip().lower() for host in raw.split(",") if host.strip())


def verify_signature(payload: bytes, sig: str, secret: Optional[str] = None) -> bool:
    """Constant-time HMAC-SHA256 check.

    No secret configured → dev mode, every request verifies. With a secret set,
    a matching signature is required (fail-closed).
    """
    key = (secret if secret is not None else _secret()).encode("utf-8")
    if not key:
        return True
    if not sig:
        return False
    expected = hmac.new(key, payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig.lower(), expected.lower())


def validate_origin(origin_header: Optional[str]) -> bool:
    """Allow-list check. No allow-list configured → open (dev mode)."""
    hosts = allowed_hosts()
    if not hosts or origin_header is None:
        return True
    host = origin_header.split(":")[0].lower()
    return host in hosts


def _clean(value: Any) -> Any:
    if isinstance(value, str):
        return "".join(ch for ch in value if ch in "\n\t" or ord(ch) >= 32)
    if isinstance(value, dict):
        return {str(key).strip(): _clean(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_clean(item) for item in value]
    return value


def normalize_event(raw: Any) -> dict[str, Any]:
    """Strip control characters recursively and trim top-level keys."""
    if not isinstance(raw, dict):
        raise TypeError("event body must be a JSON object")
    return {str(key).strip(): _clean(value) for key, value in raw.items()}


def build_audit_entry(event_id: str, signature: Optional[str]) -> dict[str, Any]:
    """JSON-serialisable audit envelope for one ingested event."""
    return {"event_id": event_id, "signature_present": bool(signature)}
