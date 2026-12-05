"""Tests for the retrying webhook client."""
import pytest
import requests

import liveops.webhook_client as wc


def test_backoff_delay_grows_and_caps():
    assert wc.backoff_delay(0) == 0.5
    assert wc.backoff_delay(1) == 1.0
    assert wc.backoff_delay(10) == 8.0


def test_retry_succeeds_after_failures(monkeypatch):
    monkeypatch.setattr(wc.time, "sleep", lambda seconds: None)
    calls = {"n": 0}

    def flaky(**kwargs):
        calls["n"] += 1
        if calls["n"] < 3:
            raise requests.exceptions.ConnectionError("boom")
        return "ok"

    assert wc.retry_with_backoff(flaky, max_retries=3) == "ok"
    assert calls["n"] == 3


def test_retry_raises_after_exhaustion(monkeypatch):
    monkeypatch.setattr(wc.time, "sleep", lambda seconds: None)

    def always_fail(**kwargs):
        raise requests.exceptions.Timeout("nope")

    with pytest.raises(wc.WebhookClientError):
        wc.retry_with_backoff(always_fail, max_retries=2)


def test_send_webhook_sets_bearer_header(monkeypatch):
    captured = {}

    class FakeResponse:
        status_code = 200

    def fake_request(method, **kwargs):
        captured.update(kwargs)
        captured["method"] = method
        return FakeResponse()

    monkeypatch.setattr(wc.requests, "request", fake_request)
    response = wc.send_webhook_with_retry("https://example.test/hook", {"a": 1}, token="tok")
    assert response.status_code == 200
    assert captured["method"] == "POST"
    assert captured["headers"]["Authorization"] == "Bearer tok"
