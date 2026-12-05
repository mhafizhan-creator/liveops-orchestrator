# LiveOps Orchestrator Changelog

## [v0.4.0] - 2024-12-05

### 📊 Observability (Runtime Probes)
- /worker-health exports pool size, active workers, queue depth; gated by shutdown_event.

### 🔒 Integrity (Ingest Validation)  
- JSON Schema validation via IngestValidator; fixed error responses for malformed payloads.

### 📝 Logging & Diagnostics (Audit Sink Observability)
- AuditSinkLogger tracks flush_interval_sec violations; batch-full flushes supported.

### ⚙️ Shutdown Safety (Graceful Drain Protocol)  
- Bounded drain with configurable timeout; GracefulDrainer cooperates with worker pool lifecycle.

### 🌍 Multi-Tenant Readiness (Region Key Prefixes)  
- Region-scoped keys via key(region_id) prefixing; default="default" for audit isolation.

### 🔧 Refactoring (Single Namespace Hub)
- audit_core.py centralizes all core classes: health probes, validation, audit sinks, graceful drain, region config.

## [v0.3.0] - 2024-12-04

### ⚡ Worker Pool Architecture
- Async WorkerPool with configurable max_workers, Semaphore backpressure, poison-pill shutdown.

### 🔗 Adapters & Routing  
- Email adapter: SMTP client via smtplib; 5xx/429 triggers rate-limited retry.
- Telegram bot adapter (BotAPI): /worker-health posts pool metrics to configured channel.

## [v0.2.0] - 2024-12-03

### 🔍 Audit & Observability Foundations  
- audit_sink.py (126 lines): Structured JSONL audit trail; partitioned logging wired to Redis/Redisson where configured.
- Partitioned JSONL logger (83 lines) for high-throughput event sequencing.

## [v0.1.1] - 2024-12-02

### 🔧 Architecture Consolidation  
- Single dispatcher_worker.py handles all worker lifecycle hooks: spawn, route, shutdown.
