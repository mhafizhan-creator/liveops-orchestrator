# LiveOps Orchestrator Architecture

## High-level flow

1. **Ingestion**: Webhooks (`/events`) receive JSON payloads from upstream systems.
2. **Policy engine**: Loads `rulesets/multi-channel.yaml`, evaluates conditions, and selects adapters/actions in priority order.
3. **Dispatch layer**: Calls registered adapters (Discord, Slack, Email, Telegram) with retry/backoff wiring.
4. **Audit log**: Every call writes JSONL to disk for compliance and forensics.

## Failure paths & latency budgets

- Adapter timeout defaults: 10s per request; global dispatch budget ≤60s for P1/P2 events
- Retries (configurable): max_retries=3, base_delay=0.5s, max_delay=8.0s (exponential backoff)
- Fail-closed on invalid rulesets / missing adapters

## Latency budgets

| Path                     | Target | Max     |
|--------------------------|--------|---------|
| Policy evaluation         | <10ms  | ≤50ms   |
| Single adapter call       | <200ms | ≤800ms  |
| Full dispatch (P1/P2)      | <500ms | ≤1.5s   |

All timings are measured in production-like conditions; jitter budget assumed for network partitions and cloud DNS warm-up.

## Production notes

- Secrets (`WEBHOOK_SECRET`, `RULESET_PATH`) managed via `secrets-manager` or `.env`.
- Multi-worker deployment recommended: web (uvicorn) + policy-worker + dispatcher-worker per `docker-compose.yml`.
