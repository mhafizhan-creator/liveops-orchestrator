# LiveOps Orchestrator Architecture

## Surfaces

| Service | Port | Responsibility |
|---|---|---|
| `liveops.webhook_app` | 8001 | Ingest upstream events (`/events`), verify HMAC, sanitise |
| `liveops.dispatcher_worker` | 8003 | Queue, validate, process, expose health and drain |
| `liveops.prometheus_exporter` | 9183 | Re-publish `/worker-health` as Prometheus metrics |
| Prometheus | 9090 | Metrics store |
| Grafana | 3000 | Dashboards (auto-provisioned) |

## Ingestion path

1. `POST /events` reads the raw body, checks the HMAC-SHA256 signature against
   `WEBHOOK_SECRET` (when configured), strips control characters recursively,
   and returns a stable event id.
2. `POST /dispatch` validates the payload against `schema/ingest.json`, then
   hands an `IngestEvent` to the worker pool. A full queue returns 429 instead
   of blocking the event loop.
3. The pool runs `LIVEOPS_WORKERS` consumers over a bounded queue. Each consumer
   invokes the processor and the processor persists the record through the
   configured audit sink.

## Policy and dispatch library

`PolicyEngine` loads a YAML ruleset and returns priority-ordered routes.
`liveops.main.dispatch` sends the merged event to every matching adapter and
records a `DeliveryResult` per attempt. Invalid rulesets fail closed with exit
code 2 before anything is delivered.

## Failure behaviour

- **Full queue** → `submit` returns `False` → HTTP 429. Callers shed load; the
  loop never blocks.
- **Processor exception** → counted in `failed`, the worker survives.
- **Expired event** → dropped at submit or at dequeue, counted as failed.
- **Shutdown** → `GracefulDrainer` drains the queue with a hard timeout, then
  flushes the audit sink; anything still stuck is cancelled.
- **Sink unavailable** → `PartitionedJsonlSink.append` returns `False`; the event
  counter still advances, so data loss is visible in health metrics.

## Observability contract

`GET /worker-health` returns:

```json
{
  "healthy": true,
  "active_workers": 4,
  "queue_depth": 0,
  "processed": 128,
  "failed": 0,
  "flush_audit_sink": "idle"
}
```

The Prometheus exporter maps these to `orchestrator_workers_active`,
`orchestrator_queue_depth`, and `orchestrator_audit_flush_draining`, plus
`orchestrator_health_scrape_ok` so an unreachable dispatcher is visible as a
metric rather than a gap.

## Deployment notes

- One dispatcher process owns one queue. Horizontal scaling today means sharding
  producers by tenant or region; a Redis-backed queue is on the roadmap.
- `LIVEOPS_AUDIT_DIR` must be writable by the service user and treated as
  sensitive.
- `/dispatch` is unauthenticated: keep it on a private network.
