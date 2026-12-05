# Changelog

All notable changes to this project will be documented in this file. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.3/), adapted for a production-grade multi-channel orchestrator.

## [v0.3.0] - 2024-12-05

### ✨ Features
- **Worker Pool Architecture** (`src/liveops/core/multi_worker_pool.py`)
  - Async worker pool with configurable concurrency (default: 4 workers)
  - Backpressure via `asyncio.Semaphore` to prevent queue starvation
  - Poison-pill shutdown protocol for graceful termination
  - Priority-aware event ingestion with optional TTL expiration

### 🔧 Refactoring
- Normalized package imports across `src/liveops/*` for public API stability
- Consolidated adapter registry pattern under `.liveops.*` namespace conventions

### 📦 Releases
- Tagged as **v0.3.0** (commit 8bff2a5)
- Release notes: async pool with backpressure and poison-pill shutdown

## [v0.2.0] - 2024-12-04

### ✨ Features
- **Multi-worker Entrypoint** (`src/liveops/dispatcher_worker.py`)
  - Isolated adapter lifecycle per worker process
  - Event queue eagerly initialized on startup (`event_queue` in `start()`)

### 🏗️ Architecture
- **Audit Sink Pluggability** (`src/liveops/core/audit_sink.py`)
  - ABC-based pluggable sinks: `PartitionedJsonlSink`, `RedisAuditSink`
  - Flush interval batching (5s default, batch size 100)

### 📝 Logging
- **Partitioned JSONL Writer** (`src/liveops/logging/partitioned_jsonl.py`)
  - Async writer with automatic partition rotation by date
  - Partition IDs: `worker-{YYYYmmddHHMMSSffffff}` for distributed tracing

### 🔧 Refactoring
- Normalized package paths to `.liveops.*` imports in `src/__init__.py`
- Consolidated webhook client utilities into reusable modules

### 📦 Releases
- Tagged as **v0.2.0** (commit 867d6b9)
- Release notes: multi-worker entrypoint, Redis audit sinks, partitioned JSONL logging

## [v0.1.1] - 2024-12-03

### 🔧 Refactoring
- Consolidated adapter implementations under `src/liveops/adapters/`
- Unified test suite for email and telegram adapters

### 📦 Releases
- Tagged as **v0.1.1** (commit 5f886e3)
- Release notes: refactor(import): normalize package paths for public API

## [v0.1.0] - 2024-12-02

### ✨ Features
- Initial multi-channel adapter implementations (email, telegram, discord, slack)
- Core webhook client with exponential backoff retry logic
- Health endpoint and metrics surface (`GET /metrics`, `GET /health`)

### 📦 Releases
- Tagged as **v0.1.0** (initial release)
- Release notes: initial public API, adapter implementations, CI/CD pipeline
