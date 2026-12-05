"""Smoke tests for the Prometheus exporter's metric rendering."""
import liveops.prometheus_exporter as exporter


def _prime(monkeypatch, payload):
    monkeypatch.setattr(exporter, "_fetch_health", lambda: payload)
    exporter._cache = {}
    exporter._cached_at = 0.0


def test_render_metrics_healthy(monkeypatch):
    _prime(
        monkeypatch,
        {"active_workers": 4, "queue_depth": 127, "flush_audit_sink": "draining"},
    )
    text = exporter.render_metrics()
    assert "orchestrator_health_scrape_ok{" in text
    assert 'orchestrator_workers_active{pool="worker_pool"} 4' in text
    assert 'orchestrator_queue_depth{pool="worker_pool"} 127' in text
    assert 'orchestrator_audit_flush_draining{pool="worker_pool"} 1' in text


def test_render_metrics_unreachable(monkeypatch):
    _prime(monkeypatch, {})
    lines = exporter.render_metrics().splitlines()
    assert any(
        "orchestrator_health_scrape_ok" in line and line.endswith(" 0")
        for line in lines
    )
    assert 'orchestrator_workers_active{pool="worker_pool"} 0' in lines
