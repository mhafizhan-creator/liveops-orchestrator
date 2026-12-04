"""Tests for dispatch wiring and CLI behaviour."""
from unittest import mock

from liveops.adapters.base import BaseAdapter, DeliveryResult
from liveops.core.policy import PolicyEngine
from liveops.main import build_adapters, dispatch, main


def make_engine(tmp_path):
    path = tmp_path / "rules.yaml"
    path.write_text(
        """
rules:
  - name: p1
    priority: 10
    when: {level: P1}
    actions:
      discord: {type: alert}
      slack: {type: alert}
  - name: nothing
    priority: 1
    when: {level: NOPE}
    actions:
      discord: {type: ignore}
""",
        encoding="utf-8",
    )
    return PolicyEngine(path)


class RecordingAdapter(BaseAdapter):
    platform = "discord"

    def __init__(self):
        super().__init__("https://example.invalid/hook")
        self.events = []

    def send_event(self, event):
        self.events.append(event)
        return DeliveryResult(platform=self.platform, ok=True, status="delivered", latency_ms=0.1)


def test_dispatch_sends_matching_actions_only(tmp_path):
    engine = make_engine(tmp_path)
    adapter = RecordingAdapter()
    results = dispatch(engine, {"level": "P1", "message": "x"}, {"discord": adapter})
    assert len(results) == 1
    assert len(adapter.events) == 1


def test_dispatch_no_match_sends_nothing(tmp_path):
    engine = make_engine(tmp_path)
    adapter = RecordingAdapter()
    results = dispatch(engine, {"level": "quiet"}, {"discord": adapter})
    assert results == []
    assert adapter.events == []


def test_dispatch_skips_unconfigured_platform(tmp_path):
    engine = make_engine(tmp_path)
    results = dispatch(engine, {"level": "P1"}, {})
    assert results == []


def test_build_adapters_filters_empty_urls():
    built = build_adapters({"discord": "", "slack": "https://example.invalid/hook"})
    assert list(built) == ["slack"]


def test_cli_validate_ok_and_bad(tmp_path, capsys):
    good = tmp_path / "good.yaml"
    good.write_text("rules:\n  - name: x\n    actions: {discord: {}}\n", encoding="utf-8")
    assert main(["validate-ruleset", str(good)]) == 0
    assert "VALID" in capsys.readouterr().out

    bad = tmp_path / "bad.yaml"
    bad.write_text("rules: [", encoding="utf-8")
    assert main(["validate-ruleset", str(bad)]) == 2
    assert "INVALID" in capsys.readouterr().err


def test_cli_status(capsys):
    assert main(["status"]) == 0
    out = capsys.readouterr().out
    assert "ruleset default" in out


def test_cli_run_reports_ready(tmp_path, capsys):
    rules = tmp_path / "r.yaml"
    rules.write_text("rules:\n  - name: x\n    actions: {discord: {}}\n", encoding="utf-8")
    code = main(["run", "--ruleset", str(rules)])
    assert code == 0
    assert "liveops ready" in capsys.readouterr().out


def test_run_orchestrator_bad_ruleset(tmp_path, capsys):
    rules = tmp_path / "broken.yaml"
    rules.write_text("rules: [", encoding="utf-8")
    with mock.patch("liveops.main.DEFAULT_AUDIT", tmp_path / "audit.jsonl"):
        assert main(["run", "--ruleset", str(rules)]) == 2
