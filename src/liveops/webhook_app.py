"""FastAPI webhook receiver for upstream event sources."""
from __future__ import annotations

import hashlib
import json
from typing import Any, Optional

from fastapi import FastAPI, Header, HTTPException, Request

from . import __version__
from .webhook_server import (
    build_audit_entry,
    normalize_event,
    validate_origin,
    verify_signature,
)

app = FastAPI(
    title="LiveOps Orchestrator Webhook",
    description="Ingestion endpoint for upstream event sources.",
    version=__version__,
)


@app.get("/health")
async def health_check() -> dict[str, Any]:
    return {"status": "healthy", "service": "liveops-orchestrator", "version": __version__}


@app.get("/metrics")
async def metrics_endpoint() -> dict[str, Any]:
    return {"service": "liveops-orchestrator", "version": __version__, "ready": True}


def _event_id(event: dict[str, Any]) -> str:
    canonical = json.dumps(event, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()[:32]


@app.post("/events", status_code=201)
async def ingest_event(
    request: Request,
    x_signature: Optional[str] = Header(default=None),
    x_origin: Optional[str] = Header(default=None),
) -> dict[str, Any]:
    """Ingest one upstream event.

    The HMAC is computed over the exact request bytes. Invalid JSON or a
    non-object body returns 422; a bad signature or disallowed origin returns 401.
    """
    raw_body = await request.body()
    try:
        body: Any = json.loads(raw_body or b"{}")
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=422, detail="invalid_json") from exc

    try:
        event = normalize_event(body)
    except TypeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not verify_signature(raw_body, x_signature or ""):
        raise HTTPException(status_code=401, detail="signature_verification_failed")
    if not validate_origin(x_origin):
        raise HTTPException(status_code=401, detail="origin_not_allowed")

    event_id = _event_id(event)
    return {
        "event_id": event_id,
        "signature_verified": bool(x_signature),
        **build_audit_entry(event_id, x_signature),
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("liveops.webhook_app:app", host="0.0.0.0", port=8001)  # nosec B104 - container service
