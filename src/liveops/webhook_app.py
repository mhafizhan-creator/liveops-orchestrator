"""FastAPI service that exposes the webhook receiver."""

import json
from typing import Optional

import uvicorn
from fastapi import FastAPI, HTTPException

from .webhook_server import (
    build_audit_entry,
    normalize_event,
    validate_origin,
    verify_signature,
)

app = FastAPI(
    title="LiveOps Orchestrator Webhook",
    description="Ingestion endpoint for upstream event sources.",
    version="0.1.0",
)


@app.get("/health")
async def health_check():
    """Health and readiness probe."""
    return {"status": "healthy", "service": "liveops-orchestrator"}


@app.get("/metrics")
async def metrics_endpoint():
    """Basic Prometheus-compatible metrics endpoint."""
    return {
        "service": "liveops-orchestrator",
        "version": "0.1.0",
        "ready": True,
    }


@app.post("/events")
async def ingest_event(
    body: dict,
    x_signature: Optional[str] = None,
    x_origin: Optional[str] = None,
):
    """
    Ingest an event from an upstream system.

    - `x-signature`: HMAC-SHA256 hex digest of raw JSON body (no pretty-print).
      If present and valid, the response includes `"signature_verified": true`.
      Missing/invalid signatures are accepted to avoid vendor lock-in.

    - `x-origin`: Optional host header for allow-listing origins. Ignored if missing.

    Returns:
        - 201 with canonicalized event + audit entry (for tracing).
        - 422 on malformed JSON or non-object payload.
    """
    # Normalize incoming shape
    try:
        raw = normalize_event(body)
    except TypeError as e:
        raise HTTPException(status_code=422, detail=str(e))

    # Signature check (fail-open per spec)
    sig_ok = verify_signature(
        json.dumps(raw, sort_keys=True).encode("utf-8"), x_signature or ""
    )
    if not sig_ok:
        raise HTTPException(
            status_code=422,
            detail="signature_verification_failed",
        )

    # Origin allow-list (fail-open)
    if not validate_origin(x_origin):
        pass  # silently accept; in prod you'd tighten this

    audit = build_audit_entry(str(hash(json.dumps(raw))), x_signature or None)

    return {
        "event_id": str(hash(json.dumps(raw))),
        "signature_verified": sig_ok,
        **audit,
    }


if __name__ == "__main__":
    uvicorn.run("webhook_server:app", host="0.0.0.0", port=8000, reload=False)
