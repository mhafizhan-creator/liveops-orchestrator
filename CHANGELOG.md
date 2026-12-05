# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project uses
[semantic versioning](https://semver.org/).

## [v0.5.0] - 2026-12-05

Production hardening: the v0.4 layer is now implemented, tested end to end, and
the CI pipeline is green.

### ✨ Features
- **Real worker pool** (`src/liveops/core/multi_worker_pool.py`): bounded `asyncio.Queue`,
  non-blocking `submit` with 429 backpressure, poison-pill shutdown, hard-timeout drain,
  processed/failed counters.
- **Dispatcher service** (`src/liveops/dispatcher_worker.py`): `/dispatch`, `/drain`,
  `/health`, `/worker-health`; each event is persisted by the configured audit sink.
- **JSON Schema validation** (`src/liveops/core/ingest_validator.py`, `schema/ingest.json`):
  invalid payloads are rejected with 422 before they reach the queue.
- **Health probes** (`src/liveops/core/health_probes.py`): truthful
  `healthy / active_workers / queue_depth / processed / failed / flush_audit_sink` snapshot.
- **Graceful shutdown** (`src/liveops/core/graceful_shutdown.py`): bounded drain of the pool
  followed by an audit-sink flush.
- **Region-scoped keys** (`src/liveops/core/region_config.py`): `RegionConfig("eu").key("audit")`
  → `liveops:eu:audit`.
- **Prometheus exporter** (`src/liveops/prometheus_exporter.py`): stdlib-only `/metrics`
  on port 9183 scraping `/worker-health`.
- **Grafana dashboard** (`dashboards/liveops-grafana.json`) provisioned by Docker Compose,
  alongside Prometheus and Grafana services.
- **Webhook hardening**: HMAC computed over raw request bytes; secret and origin
  allow-list read from the environment; recursive control-character sanitising.

### 🔧 Fixed
- `IngestValidator` was missing `import json` and its default schema file did not exist.
- `WorkerPool` used a non-existent `Event.wait_for` and never consumed events.
- `WorkerPoolHealth` dereferenced attributes the pool never had.
- `audit_sink.PartitionedJsonlSink` wrote records without newline delimiters and never
  initialised its partition.
- `RedisAuditSink` leaked its batch and slept mid-flush.
- `build-image.yml` contained a malformed multi-line `tags:` block that broke the
  release workflow.
- Dockerfile referenced `gunicorn` without declaring it; Compose referenced
  `liveops.policy_worker` and `liveops.test_app`, which did not exist.
- Webhook client never actually slept between retries.

### 🧪 Tests & CI
- 80 tests, 88% line coverage (gate: 60%); ruff and bandit clean.
- Removed placeholder assertions (`assert True`, `... or True`) and the leftover
  `tests/_quick_verify.py` script.
- Compose validation step added to CI.

### 📦 Packaging
- Version aligned to 0.5.0 across `pyproject.toml` and `liveops.__version__`.
- Declared real dependencies: fastapi, uvicorn, gunicorn, jsonschema.
- Optional `redis` extra for `RedisAuditSink`.

## [v0.4.0] - 2024-12-05

First pass at observability and integrity modules (`health_probes`, `ingest_validator`,
`audit_logger`, `graceful_shutdown`, `region_config`). These shipped as skeletal
implementations and were replaced with working, tested versions in v0.5.0.

n## [v0.4.0] - 2024-12-05

### 📊 Observability
- /worker-health endpoint exposes pool size, active workers, queue depth.

### 🔒 Integrity
- JSON Schema ingest validation blocks malformed events.

### ⚙️ Shutdown Safety
- Graceful drainer bounds flush duration and syncs final audit state.

## [v0.3.0] - 2024-12-05

### ✨ Features
- Async worker pool with configurable concurrency and semaphore backpressure.
- Poison-pill shutdown protocol.

### 🔧 Refactoring
- Normalised package imports under `src/liveops/`.

## [v0.2.0] - 2024-12-04

### ✨ Features
- Multi-worker entrypoint (`dispatcher_worker.py`) with isolated adapter lifecycle.
- Pluggable audit sinks: partitioned JSONL and Redis.
- Partitioned JSONL writer with date-based partitioning.

## [v0.1.0] - 2024-12-03

### ✨ Features
- Policy engine with priority-ordered YAML rulesets.
- Discord and Slack webhook adapters with audit logging.
- HMAC-SHA256 webhook receiver (`/events`).
- CLI: `validate-ruleset`, `run`, `status`.

[v0.5.0]: https://github.com/mhafizhan-creator/liveops-orchestrator/compare/v0.4.0...v0.5.0
[v0.4.0]: https://github.com/mhafizhan-creator/liveops-orchestrator/compare/v0.3.0...v0.4.0
[v0.3.0]: https://github.com/mhafizhan-creator/liveops-orchestrator/compare/v0.2.0...v0.3.0
[v0.2.0]: https://github.com/mhafizhan-creator/liveops-orchestrator/compare/v0.1.1...v0.2.0
[v0.1.0]: https://github.com/mhafizhan-creator/liveops-orchestrator/releases/tag/v0.1.0
