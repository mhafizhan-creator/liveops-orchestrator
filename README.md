# LiveOps Orchestrator

A cross-channel command bus for teams running Discord and Slack side by side. One
ruleset decides where an event goes; the adapters deliver it; every attempt lands in
an append-only audit log.

```text
event ──▶ PolicyEngine ──▶ matching rules (priority order) ──▶ adapters ──▶ Discord / Slack
                                                             └──▶ logs/audit.jsonl
```

## Status

- `v0.1.0` — scaffold: policy engine, Discord + Slack webhook adapters, audit log, CLI.
- CI: ruff + pytest (coverage gate 60%) + bandit on every push and PR.

## Quick start

```bash
git clone https://github.com/mhafizhan-creator/liveops-orchestrator.git
cd liveops-orchestrator
python -m pip install -r requirements-dev.txt

# validate the bundled ruleset
PYTHONPATH=src python -m liveops.main validate-ruleset rulesets/multi-channel.yaml

# start (loads ruleset, builds adapters, prints readiness)
PYTHONPATH=src python -m liveops.main run --ruleset rulesets/multi-channel.yaml
```

Installable entry point (after `pip install -e .`):

```bash
liveops validate-ruleset rulesets/multi-channel.yaml
liveops run
liveops status
```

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
pytest --cov=liveops --cov-report=term-missing -q       # tests + coverage
bandit -r src/liveops/ -ll                              # security scan
```

Current: 21 tests, 96% line coverage.

## Roadmap

- [x] Inbound HTTP server with HMAC-SHA256 signature verification (`/events`)
- [ ] Configurable webhook URLs and signing keys per environment (`.env` / `.toml`)
- [ ] Exponential backoff + secondary-channel failover on non-2xx responses
- [ ] Email adapter (SMTP) and Telegram adapter
- [ ] Multi-worker deployment with Redis-backed audit log compaction

## License

MIT — see [LICENSE](LICENSE).
