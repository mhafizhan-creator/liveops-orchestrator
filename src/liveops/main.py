"""Main orchestrator: wire policy engine to adapters, dispatch, audit."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from .adapters import AuditLog, DiscordAdapter, SlackAdapter
from .adapters.base import BaseAdapter, DeliveryResult
from .core.policy import PolicyEngine, RulesetError

DEFAULT_RULESET = Path("rulesets/multi-channel.yaml")
DEFAULT_AUDIT = Path("logs/audit.jsonl")

ADAPTERS: dict[str, type[BaseAdapter]] = {
    "discord": DiscordAdapter,
    "slack": SlackAdapter,
}


def build_adapters(config: dict[str, Any]) -> dict[str, BaseAdapter]:
    """Instantiate configured adapters from webhook URLs.

    config shape: {"discord": "<webhook url>", "slack": "<webhook url>"}
    Missing platforms are skipped; unknown platform keys raise KeyError.
    """
    built: dict[str, BaseAdapter] = {}
    for platform, url in config.items():
        cls = ADAPTERS[platform]
        adapter = cls(webhook_url=url)
        if adapter.configured:
            built[platform] = adapter
    return built


def dispatch(
    engine: PolicyEngine,
    event: dict[str, Any],
    adapters: dict[str, BaseAdapter],
    audit: AuditLog | None = None,
) -> list[DeliveryResult]:
    """Evaluate event against ruleset and send via each matching action.

    Fail-closed: an event with no matching route returns an empty list and is
    never sent. Unconfigured adapters are skipped, not treated as success.
    """
    results: list[DeliveryResult] = []
    for route in engine.evaluate(event):
        for platform, payload in route["actions"].items():
            adapter = adapters.get(platform)
            if adapter is None:
                continue
            merged = {
                **event,
                **(payload if isinstance(payload, dict) else {"message": str(payload)}),
            }
            result = adapter.send_event(merged)
            results.append(result)
            if audit is not None:
                audit.record(result)
    return results


def run_orchestrator(
    ruleset_path: str | Path = DEFAULT_RULESET,
    audit_path: str | Path = DEFAULT_AUDIT,
    webhooks: dict[str, Any] | None = None,
) -> int:
    """Load ruleset, build adapters, report readiness. Returns exit code."""
    try:
        engine = PolicyEngine(ruleset_path)
    except RulesetError as exc:
        print(f"ruleset error: {exc}", file=sys.stderr)
        return 2

    adapters = build_adapters(webhooks or {})
    audit = AuditLog(Path(audit_path))
    rule_count = len(engine.ruleset.get("rules", []))
    print(f"liveops ready: {rule_count} rule(s), adapters={sorted(adapters) or 'none'}")
    print(f"audit log: {audit.path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="liveops", description="LiveOps multi-channel orchestrator"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="load ruleset and start")
    run_p.add_argument("--ruleset", default=str(DEFAULT_RULESET))

    val_p = sub.add_parser("validate-ruleset", help="validate a ruleset file")
    val_p.add_argument("path", nargs="?", default=str(DEFAULT_RULESET))

    sub.add_parser("status", help="show current configuration summary")

    args = parser.parse_args(argv)

    if args.command == "validate-ruleset":
        try:
            engine = PolicyEngine(args.path)
        except RulesetError as exc:
            print(f"INVALID: {exc}", file=sys.stderr)
            return 2
        print(f"VALID: {len(engine.ruleset.get('rules', []))} rule(s) in {args.path}")
        return 0

    if args.command == "status":
        print(f"ruleset default: {DEFAULT_RULESET}")
        print(f"audit default:   {DEFAULT_AUDIT}")
        return 0

    return run_orchestrator(ruleset_path=args.ruleset)


if __name__ == "__main__":
    raise SystemExit(main())
