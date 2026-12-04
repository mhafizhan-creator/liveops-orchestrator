"""Event-driven policy evaluation engine.

Loads a YAML ruleset and decides which adapters should receive an event.
Evaluation is pure: no I/O beyond reading the ruleset at construction time.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml


class RulesetError(ValueError):
    """Raised when a ruleset is malformed."""


class PolicyEngine:
    """Evaluates rulesets and returns ordered dispatch targets."""

    def __init__(self, ruleset_path: str | Path | None = None) -> None:
        self.ruleset: dict[str, Any] = {"rules": []}
        if ruleset_path is not None:
            self.load(ruleset_path)

    def load(self, ruleset_path: str | Path) -> None:
        path = Path(ruleset_path)
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise RulesetError(f"invalid YAML in {path}: {exc}") from exc
        except OSError as exc:
            raise RulesetError(f"cannot read {path}: {exc}") from exc

        if data is None or not isinstance(data, dict):
            raise RulesetError(f"{path}: top level must be a mapping")
        rules = data.get("rules", [])
        if not isinstance(rules, list):
            raise RulesetError(f"{path}: 'rules' must be a list")
        for idx, rule in enumerate(rules):
            if not isinstance(rule, dict):
                raise RulesetError(f"{path}: rule #{idx} must be a mapping")
            if "actions" not in rule or not isinstance(rule["actions"], dict):
                raise RulesetError(f"{path}: rule #{idx} needs an 'actions' mapping")
        self.ruleset = data

    def evaluate(self, event: dict[str, Any]) -> list[dict[str, Any]]:
        """Return matching routes, highest priority first."""
        matches: list[dict[str, Any]] = []
        for rule in self.ruleset.get("rules", []):
            if self._matches(rule, event):
                matches.append(
                    {
                        "name": rule.get("name", "unnamed"),
                        "priority": int(rule.get("priority", 0)),
                        "actions": dict(rule.get("actions", {})),
                    }
                )
        return sorted(matches, key=lambda m: m["priority"], reverse=True)

    def _matches(self, rule: dict[str, Any], event: dict[str, Any]) -> bool:
        conditions = rule.get("when")
        if not conditions:
            return True
        if not isinstance(conditions, dict):
            raise RulesetError("rule 'when' must be a mapping")
        return all(
            self._condition_ok(event.get(field), pattern)
            for field, pattern in conditions.items()
        )

    def _condition_ok(self, actual: Any, pattern: Any) -> bool:
        actual_s = "" if actual is None else str(actual)
        if isinstance(pattern, bool):
            return bool(actual) is pattern
        if isinstance(pattern, dict) and "regex" in pattern:
            return re.search(str(pattern["regex"]), actual_s, re.IGNORECASE) is not None
        if isinstance(pattern, (list, tuple, set)):
            return actual_s.lower() in {str(p).lower() for p in pattern}
        return actual_s.lower() == str(pattern).lower()
