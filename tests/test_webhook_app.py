"""API tests for the webhook receiver."""
import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from liveops.webhook_app import app


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.delenv("WEBHOOK_SECRET", raising=False)
    monkeypatch.delenv("WEBHOOK_ALLOWED_HOSTS", raising=False)
    return TestClient(app)


def test_health(client):
    body = client.get("/health").json()
    assert body["status"] == "healthy"
    assert body["version"] == "0.5.0"


def test_events_unsigned_dev_mode(client):
    resp = client.post("/events", json={"level": "P1", "message": "fiber cut"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["signature_verified"] is False
    assert body["signature_present"] is False
    assert len(body["event_id"]) == 32


def test_events_reject_bad_signature(client, monkeypatch):
    monkeypatch.setenv("WEBHOOK_SECRET", "s3cret")
    resp = client.post("/events", json={"level": "P1"}, headers={"x-signature": "deadbeef"})
    assert resp.status_code == 401


def test_events_accept_valid_signature(client, monkeypatch):
    monkeypatch.setenv("WEBHOOK_SECRET", "s3cret")
    payload = json.dumps({"level": "P1"}).encode()
    signature = hmac.new(b"s3cret", payload, hashlib.sha256).hexdigest()
    resp = client.post(
        "/events",
        content=payload,
        headers={"x-signature": signature, "content-type": "application/json"},
    )
    assert resp.status_code == 201
    assert resp.json()["signature_verified"] is True


def test_events_reject_non_object(client):
    assert client.post("/events", json=["not", "an", "object"]).status_code == 422


def test_events_reject_invalid_json(client):
    resp = client.post(
        "/events", content=b"{nope", headers={"content-type": "application/json"}
    )
    assert resp.status_code == 422


def test_events_reject_disallowed_origin(client, monkeypatch):
    monkeypatch.setenv("WEBHOOK_ALLOWED_HOSTS", "example.com")
    resp = client.post(
        "/events", json={"level": "P1"}, headers={"x-origin": "evil.test"}
    )
    assert resp.status_code == 401
