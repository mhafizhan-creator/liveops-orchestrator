"""Tests for adapters: unconfigured, delivered, HTTP error, network error."""
from unittest import mock

import requests

from liveops.adapters import AuditLog, DiscordAdapter, SlackAdapter
from liveops.adapters.base import DeliveryResult


def test_unconfigured_returns_failure():
    for cls in (DiscordAdapter, SlackAdapter):
        result = cls().send_event({"message": "x"})
        assert isinstance(result, DeliveryResult)
        assert result.ok is False
        assert result.status == "unconfigured"


def test_discord_delivered():
    adapter = DiscordAdapter(webhook_url="https://example.invalid/hook")
    fake = mock.Mock(status_code=204)
    with mock.patch("requests.post", return_value=fake) as post:
        result = adapter.send_event({"level": "p1", "type": "alert", "message": "core"})
    assert result.ok is True
    assert result.status == "delivered"
    assert result.platform == "discord"
    assert "core" in post.call_args.kwargs["json"]["content"]


def test_slack_http_error_status():
    adapter = SlackAdapter(webhook_url="https://example.invalid/hook")
    fake = mock.Mock(status_code=500)
    with mock.patch("requests.post", return_value=fake):
        result = adapter.send_event({"message": "x"})
    assert result.ok is False
    assert result.status == "http_500"


def test_request_exception_is_caught():
    adapter = SlackAdapter(webhook_url="https://example.invalid/hook")
    with mock.patch("requests.post", side_effect=requests.RequestException("boom")):
        result = adapter.send_event({"message": "x"})
    assert result.ok is False
    assert result.status == "error"


def test_audit_log_appends_jsonl(tmp_path):
    log = AuditLog(tmp_path / "audit.jsonl")
    log.record(DeliveryResult(platform="discord", ok=True, status="delivered", latency_ms=1.5))
    log.record(DeliveryResult(platform="slack", ok=False, status="error", latency_ms=2.0))
    lines = (tmp_path / "audit.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    assert '"platform": "discord"' in lines[0]
    assert len(log.entries) == 2
