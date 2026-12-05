# LiveOps Orchestrator

[![CI](https://github.com/mhafizhan-creator/liveops-orchestrator/actions/workflows/ci.yml/badge.svg)](https://github.com/mhafizhan-creator/liveops-orchestrator/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![Tests: 80 passing](https://img.shields.io/badge/tests-80%20passing-brightgreen.svg)](https://github.com/mhafizhan-creator/liveops-orchestrator/actions/workflows/ci.yml)
[![Coverage: 87%](https://img.shields.io/badge/coverage-87%25-success.svg)](https://github.com/mhafizhan-creator/liveops-orchestrator/actions/workflows/ci.yml)

**The smart mailroom for your computer messages.**

Your business sends messages all day — alerts, customer sign-ups, server outages, fiber cuts. LiveOps Orchestrator receives them, decides where each one goes, delivers it, and writes everything down in a permanent logbook. Nothing disappears silently.

One ruleset decides the destination. Adapters deliver to Discord, Slack, email, and Telegram. Every attempt is recorded.

---

## What it does, in plain terms

| Step | What happens | Real-world analogy |
|------|-------------|-------------------|
| **1. Receive** | A message arrives over the internet. The system checks it's authentic, scrubs junk characters, and assigns an ID. | Mailroom checks the signature on a letter and logs it. |
| **2. Sort** | A ruleset you write decides where the message goes. "P1 emergency → Discord + email on-call." "Routine update → Slack only." | Sorting office routes letters by address and priority. |
| **3. Deliver** | Separate drivers for Discord, Slack, email, Telegram. If one is busy or down, it retries automatically. | Delivery drivers for each channel. If Telegram says "try later," the driver waits and retries. |
| **4. Record** | Every attempt — success or failure — is written to an append-only logbook that can't be edited after the fact. | Logbook that proves what happened and when. |

---

## Architecture

```mermaid
flowchart TD
    A[Incoming Event] --> B[/events Webhook]
    B --> C{HMAC Verified?}
    C -- Yes --> D[Policy Engine]
    C -- No --> E[401 Rejected]
    D --> F[Ruleset Match]
    F --> G[Adapter: Discord]
    F --> H[Adapter: Slack]
    F --> I[Adapter: Email]
    F --> J[Adapter: Telegram]
    G --> K[Audit Log]
    H --> K
    I --> K
    J --> K
    D --> L[/dispatch WorkerPool]
    L --> M[Bounded Queue]
    M --> N[Processor]
    N --> O[Health Probe /worker-health]
    O --> P[Prometheus]
    P --> Q[Grafana Dashboard]
    K --> R[(Partitioned JSONL or Redis)]
```

---

## Features

<details>
<summary><b>📨 Ingestion & Security</b></summary>

- `POST /events` — webhook receiver with HMAC-SHA256 signature verification
- Optional origin allow-list (block unknown hosts)
- Recursive control-character sanitising
- Returns stable event ID for tracing

</details>

<details>
<summary><b>🔀 Routing & Rules</b></summary>

- YAML rulesets with priority ordering
- Match by level (P1, critical), boolean flags, or message regex
- Catch-all rules for anything unmatched
- Invalid rulesets fail before anything is dispatched

</details>

<details>
<summary><b>🚚 Delivery & Adapters</b></summary>

- Discord, Slack, Email (SMTP), Telegram
- Telegram pagination (50 chat IDs per batch) + 429 rate-limit backoff
- Email TLS with starttls
- Unconfigured adapters are skipped, never counted as success

</details>

<details>
<summary><b>⚙️ Worker Pool & Reliability</b></summary>

- Bounded async queue — full queue returns 429 instead of blocking
- Poison-pill shutdown: workers finish in-flight work, then exit
- Graceful drain with hard timeout (stuck workers cancelled)
- Processed / failed counters for observability

</details>

<details>
<summary><b>📊 Observability</b></summary>

- `GET /worker-health` — pool size, active workers, queue depth, drain status
- `GET /drain` — bounded drain of queue and audit sink
- Prometheus exporter on `:9183/metrics`
- Auto-provisioned Grafana dashboard via Docker Compose
- Audit sinks: partitioned JSONL (default) or Redis batching

</details>

<details>
<summary><b>🌍 Multi-Region</b></summary>

- Region-scoped key prefixes (`liveops:eu-west:audit:...`)
- Prevents cross-tenant noise in shared storage

</details>

---

## Quick Start — Docker (recommended)

```bash
git clone https://github.com/mhafizhan-creator/liveops-orchestrator.git
cd liveops-orchestrator
docker compose up --build
```

| Service | URL | What it does |
|---------|-----|--------------|
| **Webhook** | http://localhost:8001/health | Receives events (`/events`) |
| **Dispatcher** | http://localhost:8003/worker-health | Queue, health, drain |
| **Prometheus** | http://localhost:9090 | Metrics store |
| **Grafana** | http://localhost:3000 | Dashboard (admin / admin) |

Grafana provisions the **LiveOps Orchestrator — Worker Health** dashboard automatically.

---

## Quick Start — Local (no Docker)

```bash
python -m pip install -r requirements-dev.txt

# Validate a ruleset
PYTHONPATH=src python -m liveops.main validate-ruleset rulesets/multi-channel.yaml

# Run the services (three terminals)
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

---

## API Reference

| Endpoint | Method | What it does |
|----------|--------|--------------|
| `/events` | POST | Verify HMAC, sanitise, return 201 + event ID |
| `/dispatch` | POST | Validate against schema, enqueue; 202 accepted, 422 invalid, 429 queue full |
| `/worker-health` | GET | Returns `{healthy, active_workers, queue_depth, processed, failed, flush_audit_sink}` |
| `/drain` | POST | Bounded drain of queue and audit sink |
| `/health` | GET | Liveness check for both services |
| `:9183/metrics` | GET | Prometheus text exposition format |

**Environment variables:** `WEBHOOK_SECRET`, `WEBHOOK_ALLOWED_HOSTS` (comma list), `LIVEOPS_WORKERS`, `LIVEOPS_QUEUE_MAX`, `LIVEOPS_AUDIT_DIR`.

---

## Ruleset Format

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

**How rules work:**

- Rules without `when` match everything (use as a low-priority catch-all)
- Higher `priority` is evaluated first
- Every adapter listed under `actions` is attempted; missing configuration is skipped, never counted as success
- Invalid rulesets fail with exit code `2` before anything is dispatched

---

## Python Usage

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

Each `DeliveryResult` carries `platform`, `ok`, `status` (`delivered`, `http_500`, `error`, `unconfigured`) and `latency_ms`.

---

## Development

```bash
# Lint
ruff check src/ tests/

# Tests + coverage gate (60%)
pytest --cov=liveops --cov-report=term-missing -q

# Security scan
bandit -r src/liveops/ -ll
```

**Current:** 80 tests passing, 87% coverage.

---

## Roadmap

- [ ] Redis-backed queue so any dispatcher replica can consume the same work
- [ ] Per-tenant rate limiting on `/dispatch`
- [ ] Helm chart and Kubernetes probes
- [ ] Message splitting for the Telegram adapter

---

## License

MIT — see [LICENSE](LICENSE). Free to use, modify, and distribute.

---

*Built for teams that need reliable message routing without the infrastructure headache.*
