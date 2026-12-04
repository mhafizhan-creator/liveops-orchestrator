# LiveOps Orchestrator

Multi-channel command bus for teams managing Discord/Slack workspaces at scale. Unifies bot commands, announcements, and incident routing across platforms using a single policy engine.

## Quick Start

```bash
git clone https://github.com/YOUR_ORG/liveops-orchestrator.git
cd liveops-orchestrator && pip install -r requirements.txt
python src/liveops/main.py run --ruleset rulesets/multi-channel.yaml
```

## Core Features

- **Event-driven policy engine** – Define complex routing rules in YAML (P1 incidents → Discord + Slack + Email)
- **Failover dispatch** – Automatic retry through secondary channels when rate-limited or timing out
- **Audit logging** – JSONL audit trail of every dispatched event with delivery status
- **Adapter abstraction** – Drop-in support for new platforms via the same PolicyEngine interface

## Architecture (Simplified)

1. **Ingestion Layer:** Webhook/CLI/API accepts events → normalized into single schema
2. **Policy Engine:** Evaluates ruleset.yaml → returns sorted list of matching routes by priority
3. **Adapter Layer:** Platform-specific connectors handle actual API calls (Discord REST v10, Slack webhooks)

## Example Ruleset Snippet

```yaml
rules:
  - name: "P1 Incident Response"
    priority: 10
    when: { level: ["P1", "critical"] }
    actions:
      discord: "{type: P1 Alert, message: Critical incident detected!}"
      slack: "{channel: #ops-alerts}"
```

## Development Workflow

- Lint: `ruff check src/` (88 char line limit enforced)
- Type safety: `mypy --strict src/liveops/`
- Test coverage target: ≥60% (`pytest --cov=liveops`)
- Security scan: `bandit -r src/liveops/`

## License

MIT – see [LICENSE](LICENSE) for details.

[Join the discussion on Discord](https://discord.gg/YOUR_INVITE)
