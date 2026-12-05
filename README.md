# LiveOps Orchestrator

[![CI](https://github.com/mhafizhan-creator/liveops-orchestrator/actions/workflows/ci.yml/badge.svg)](https://github.com/mhafizhan-creator/liveops-orchestrator/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

A cross-channel command bus for teams running Discord and Slack side by side. One
ruleset decides where an event goes; the adapters deliver it; every attempt lands in
an append-only audit log.

```text
event ──▶ /events (HMAC) ──▶ PolicyEngine ──▶ adapters ──▶ Discord / Slack / email / Telegram
                                   │
                                   └──▶ audit sinks (JSONL or Redis)

event ──▶ /dispatch ──▶ WorkerPool (bounded queue) ──▶ processor ──▶ audit sink
                                   │
                                   └──▶ /worker-health ──▶ Prometheus ──▶ Grafana
```

## Status — v0.5.0

Working and tested (80 tests, 88% line coverage):

- Policy engine: priority-ordered rules, exact/bool/regex matching, fail-closed on invalid rulesets.
- Adapters: Discord, Slack, email (SMTP), Telegram (pagination + 429 backoff).
- Webhook ingestion with HMAC-SHA256 signature verification and optional origin allow-list.
- Async worker pool: bounded queue, non-blocking `submit`, poison-pill shutdown, graceful drain.
- JSON Schema ingest validation (`schema/ingest.json`).
- Health probes: `GET /worker-health` on the dispatcher, scraped by a dependency-free Prometheus exporter (`:9183/metrics`).
- Grafana dashboard, auto-provisioned by `docker compose up`.
- Audit sinks: partitioned JSONL (default) and Redis batching (optional extra).
- Region-scoped key prefixes for multi-region deployments.

Known limits, stated plainly:

- The dispatcher pool is per-process: one service instance has its own queue. Multi-process fan-out needs the Redis queue on the roadmap.
- `/dispatch` has no authentication; run it on a private network or behind a gateway.
- The Telegram adapter batches chat IDs per API call; it does not split long messages.

## Quick start — Docker

```bash
docker compose up --build
```

| Service | URL | Purpose |
|---|---|---|
| web | http://localhost:8001/health | webhook receiver (`/events`) |
| dispatcher-worker | http://localhost:8003/worker-health | queue, health, drain |
| prometheus | http://localhost:9090 | metrics store |
| grafana | http://localhost:3000 | dashboard (admin / admin) |

Grafana provisions the **LiveOps Orchestrator — Worker Health** dashboard automatically.

## Quick start — local

```bash
python -m pip install -r requirements-dev.txt

# validate a ruleset
PYTHONPATH=src python -m liveops.main validate-ruleset rulesets/multi-channel.yaml

# run the services
PYTHONPATH=src uvicorn liveops.webhook_app:app --port 8001
PYTHONPATH=src uvicorn liveops.dispatcher_worker:app --port 8003
PYTHONPATH=src python -m liveops.prometheus_exporter   # :9183/metrics
```

Installable entry point (after `pip install -e .`):

```bash
liveops validate-ruleset rulesets/multi-channel.yaml
liveops run
liveops status
```

## API

| Endpoint | Method | Behaviour |
|---|---|---|
| `/events` | POST | Verify HMAC (when `WEBHOOK_SECRET` is set), sanitise, return 201 + event id |
| `/dispatch` | POST | Validate against `schema/ingest.json`, enqueue; 202, 422 invalid, 429 queue full |
| `/worker-health` | GET | `{healthy, active_workers, queue_depth, processed, failed, flush_audit_sink}` |
| `/drain` | POST | Bounded drain of the queue and audit sink |
| `/health` | GET | Liveness for both services |
| `:9183/metrics` | GET | Prometheus text exposition |

Environment: `WEBHOOK_SECRET`, `WEBHOOK_ALLOWED_HOSTS` (comma list),
`LIVEOPS_WORKERS`, `LIVEOPS_QUEUE_MAX`, `LIVEOPS_AUDIT_DIR`.

## Ruleset format

```yaml
rules:
  - name: P1 Incident Response
    priority: 10
    when:
      level: [P1, critical]        # exact match, case-insensitive, list = OR
    actions:
      discord: {type: alert, message: critical incident}
      slack: {type: alert}

  - name: After-hours P2
    priority: 5
    when:
      level: P2
      after_hours: true            # boolean match
    actions:
      slack: {type: oncall}

  - name: Message regex
    priority: 1
    when:
      message: {regex: "outage|down"}
    actions:
      discord: {type: notice}
```

Semantics:

- Rules without `when` match everything (use as a low-priority catch-all).
- Higher `priority` is evaluated first in the returned route list.
- Every adapter listed under `actions` is attempted; missing adapter configuration
  is skipped, never counted as success.
- Invalid rulesets fail with exit code `2` before anything is dispatched.

## Python usage

```python
from liveops import PolicyEngine
from liveops.adapters import AuditLog, DiscordAdapter, SlackAdapter
from liveops.main import dispatch

engine = PolicyEngine("rulesets/multi-channel.yaml")
adapters = {
    "discord": DiscordAdapter(webhook_url="https://discord.com/api/webhooks/..."),
    "slack": SlackAdapter(webhook_url="https://hooks.slack.com/services/..."),
}
audit = AuditLog("logs/audit.jsonl")

results = dispatch(engine, {"level": "P1", "message": "fiber cut"}, adapters, audit)
```

Each `DeliveryResult` carries `platform`, `ok`, `status` (`delivered`, `http_500`,
`error`, `unconfigured`) and `latency_ms`.

## Development

```bash
ruff check src/ tests/                                  # lint
pytest --cov=liveops --cov-report=term-missing -q       # tests + coverage gate (60%)
bandit -r src/liveops/ -ll                              # security scan
```

## Roadmap

- [ ] Redis-backed queue so any dispatcher replica can consume the same work
- [ ] Per-tenant rate limiting on `/dispatch`
- [ ] Helm chart and Kubernetes probes
- [ ] Message splitting for the Telegram adapter

## License

MIT — see [LICENSE](LICENSE).
