"""API tests for the dispatcher worker."""
import pytest
from fastapi.testclient import TestClient

from liveops.dispatcher_worker import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("LIVEOPS_AUDIT_DIR", str(tmp_path))
    monkeypatch.setenv("LIVEOPS_WORKERS", "2")
    with TestClient(app) as test_client:
        yield test_client


def test_health_reports_service(client):
    body = client.get("/health").json()
    assert body["service"] == "liveops-dispatcher"
    assert body["status"] in {"ok", "degraded"}


def test_worker_health_shape(client):
    snap = client.get("/worker-health").json()
    assert snap["active_workers"] == 2
    assert snap["queue_depth"] == 0
    assert snap["flush_audit_sink"] in {"idle", "draining"}
    assert set(snap) == {
        "healthy",
        "active_workers",
        "queue_depth",
        "processed",
        "failed",
        "flush_audit_sink",
    }


def test_dispatch_accepts_and_validates(client):
    ok = client.post("/dispatch", json={"id": "evt-1", "payload": {"k": "v"}})
    assert ok.status_code == 202
    assert ok.json()["accepted"] is True

    assert client.post("/dispatch", json={"id": "", "payload": {}}).status_code == 422
    assert client.post("/dispatch", json={"payload": {}}).status_code == 422


def test_dispatch_persists_audit_and_drains(client, tmp_path):
    client.post("/dispatch", json={"id": "evt-2", "payload": {"level": "P1"}})
    drained = client.post("/drain").json()
    assert drained["drained"] is True
    assert drained["queue_depth"] == 0

    files = list(tmp_path.glob("*/worker-*.jsonl"))
    assert files, "audit file was not written"
    assert "evt-2" in files[0].read_text(encoding="utf-8")
