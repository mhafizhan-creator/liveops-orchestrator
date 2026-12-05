"""Prometheus exporter for the LiveOps Orchestrator.

Scrapes the dispatcher's /worker-health endpoint and re-publishes it in the
Prometheus text exposition format on :9183/metrics. Stdlib only — no extra
dependency, no agent to install.

    HEALTH_URL=http://dispatcher-worker:8003/worker-health \
    EXPORTER_PORT=9183 python -m liveops.prometheus_exporter
"""
from __future__ import annotations

import json
import os
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Lock

HEALTH_URL = os.environ.get("HEALTH_URL", "http://localhost:8003/worker-health")
EXPORTER_PORT = int(os.environ.get("EXPORTER_PORT", "9183"))
CACHE_TTL_S = 1.0

if urllib.parse.urlparse(HEALTH_URL).scheme not in {"http", "https"}:
    raise ValueError(f"HEALTH_URL must be an http(s) URL, got {HEALTH_URL!r}")

_lock = Lock()
_cache: dict = {}
_cached_at: float = 0.0


def _fetch_health() -> dict:
    """Return the orchestrator health body, or {} when it cannot be reached."""
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=2) as resp:  # nosec B310 - scheme validated above
            if resp.status == 200:
                return json.loads(resp.read().decode() or "{}")
    except Exception:
        pass
    return {}


def _health() -> tuple[dict, bool]:
    """Cached health snapshot; second element is scrape success."""
    global _cache, _cached_at
    with _lock:
        if time.monotonic() - _cached_at > CACHE_TTL_S:
            _cache = _fetch_health()
            _cached_at = time.monotonic()
        return _cache, bool(_cache)


def render_metrics() -> str:
    """Render the current snapshot in Prometheus text exposition format."""
    health, ok = _health()
    workers = int(health.get("active_workers", 0) or 0)
    depth = int(health.get("queue_depth", 0) or 0)
    draining = 1 if str(health.get("flush_audit_sink", "")).lower() in {"draining", "flush"} else 0

    return "\n".join(
        [
            "# HELP orchestrator_health_scrape_ok 1 when /worker-health answered.",
            "# TYPE orchestrator_health_scrape_ok gauge",
            f'orchestrator_health_scrape_ok{{endpoint="{HEALTH_URL}"}} {int(ok)}',
            "# HELP orchestrator_workers_active Worker tasks currently alive in the pool.",
            "# TYPE orchestrator_workers_active gauge",
            f'orchestrator_workers_active{{pool="worker_pool"}} {workers}',
            "# HELP orchestrator_queue_depth Events waiting for a worker.",
            "# TYPE orchestrator_queue_depth gauge",
            f'orchestrator_queue_depth{{pool="worker_pool"}} {depth}',
            "# HELP orchestrator_audit_flush_draining 1 while the audit sink is draining to Redis.",
            "# TYPE orchestrator_audit_flush_draining gauge",
            f'orchestrator_audit_flush_draining{{pool="worker_pool"}} {draining}',
            "",
        ]
    )


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 — http.server API
        if self.path.split("?")[0] != "/metrics":
            self.send_response(404)
            self.end_headers()
            return
        body = render_metrics().encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:  # noqa: A002 — http.server API
        return


def main() -> None:
    print(f"exporter: {HEALTH_URL} -> 0.0.0.0:{EXPORTER_PORT}/metrics", flush=True)
    HTTPServer(("0.0.0.0", EXPORTER_PORT), _Handler).serve_forever()  # nosec B104 - container service


if __name__ == "__main__":
    main()
