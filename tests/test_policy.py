"""Tests for the policy engine: matching, ordering, validation."""
import pytest

from liveops.core.policy import PolicyEngine, RulesetError

RULESET = """
rules:
  - name: P1 Incident
    priority: 10
    when:
      level: [P1, critical]
    actions:
      discord: {type: alert, message: critical incident}
      slack: {type: alert}
  - name: After Hours P2
    priority: 5
    when:
      level: P2
      after_hours: true
    actions:
      slack: {type: oncall}
  - name: Regex Catch
    priority: 1
    when:
      message: {regex: "outage|down"}
    actions:
      discord: {type: notice}
  - name: Catch All
    priority: 0
    actions:
      slack: {type: info}
"""


@pytest.fixture()
def engine(tmp_path):
    path = tmp_path / "ruleset.yaml"
    path.write_text(RULESET, encoding="utf-8")
    return PolicyEngine(path)


def test_missing_file_raises(tmp_path):
    with pytest.raises(RulesetError):
        PolicyEngine(tmp_path / "nope.yaml")


def test_invalid_yaml_raises(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text("rules: [", encoding="utf-8")
    with pytest.raises(RulesetError):
        PolicyEngine(path)


def test_non_mapping_top_level_raises(tmp_path):
    path = tmp_path / "list.yaml"
    path.write_text("- one\n- two\n", encoding="utf-8")
    with pytest.raises(RulesetError):
        PolicyEngine(path)


def test_rule_without_actions_raises(tmp_path):
    path = tmp_path / "noactions.yaml"
    path.write_text("rules:\n  - name: broken\n", encoding="utf-8")
    with pytest.raises(RulesetError):
        PolicyEngine(path)


def test_p1_matches_two_actions_and_ordering(engine):
    routes = engine.evaluate({"level": "P1", "message": "link down"})
    names = [r["name"] for r in routes]
    assert names[0] == "P1 Incident"
    assert "Regex Catch" in names
    assert routes[0]["actions"].keys() == {"discord", "slack"}
    priorities = [r["priority"] for r in routes]
    assert priorities == sorted(priorities, reverse=True)


def test_boolean_condition(engine):
    hit = engine.evaluate({"level": "P2", "after_hours": True})
    assert any(r["name"] == "After Hours P2" for r in hit)
    miss = engine.evaluate({"level": "P2", "after_hours": False})
    assert not any(r["name"] == "After Hours P2" for r in miss)


def test_regex_condition(engine):
    assert any(r["name"] == "Regex Catch" for r in engine.evaluate({"message": "core DOWN"}))
    assert not any(
        r["name"] == "Regex Catch" for r in engine.evaluate({"message": "all good"})
    )


def test_catch_all_matches_anything(engine):
    routes = engine.evaluate({"level": "random"})
    assert any(r["name"] == "Catch All" for r in routes)
