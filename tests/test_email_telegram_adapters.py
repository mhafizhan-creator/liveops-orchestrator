"""Tests for the email and Telegram adapters."""
import smtplib
from unittest.mock import MagicMock, patch

import pytest

from liveops.adapters.email_adapter import EmailAdapter
from liveops.adapters.telegram_adapter import TelegramAdapter

# --- email ---------------------------------------------------------------


def test_email_happy_path():
    with patch("smtplib.SMTP") as mock_smtp:
        server = MagicMock()
        mock_smtp.return_value.__enter__.return_value = server
        adapter = EmailAdapter(smtp_host="smtp.example.com", port=587)
        ok, status = adapter.send("e1", {"subject": "P1", "body": "ok"})
    assert ok is True
    assert status == 200
    server.sendmail.assert_called_once()


def test_email_transport_error_propagates():
    with patch("smtplib.SMTP", side_effect=ConnectionError("refused")):
        adapter = EmailAdapter(smtp_host="bad.smtp", port=587)
        with pytest.raises(ConnectionError):
            adapter.send("e2", {"body": "test"})


def test_email_smtp_exception_returns_503():
    with patch("smtplib.SMTP") as mock_smtp:
        server = MagicMock()
        server.sendmail.side_effect = smtplib.SMTPServerDisconnected("gone")
        mock_smtp.return_value.__enter__.return_value = server
        adapter = EmailAdapter(smtp_host="smtp.example.com")
        ok, status = adapter.send("e3", {"to": "ops@example.com"})
    assert ok is False
    assert status == 503


# --- telegram ------------------------------------------------------------


def test_telegram_happy_path(monkeypatch):
    calls = []

    def fake_post(url, data=None, **kwargs):
        calls.append((url, data))
        return MagicMock(status_code=200, headers={})

    monkeypatch.setattr("requests.post", fake_post)
    adapter = TelegramAdapter(token="123456:ABC")
    ok, status = adapter.paginate_send(["c1", "c2"], "hello")

    assert ok is True
    assert status == 200
    assert calls[0][1]["chat_id"] == "c1,c2"
    assert calls[0][0].endswith("/bot123456:ABC/sendMessage")


def test_telegram_rate_limit_backs_off(monkeypatch):
    responses = [
        MagicMock(status_code=429, headers={"Retry-After": "0"}),
        MagicMock(status_code=200, headers={}),
    ]
    monkeypatch.setattr("requests.post", lambda *args, **kwargs: responses.pop(0))
    slept = []
    monkeypatch.setattr("time.sleep", lambda seconds: slept.append(seconds))

    ok, status = TelegramAdapter(token="t:t").paginate_send(["c"], "x")
    assert (ok, status) == (True, 200)
    assert slept == [0]


def test_telegram_paginates_in_batches_of_50(monkeypatch):
    batches = []

    def fake_post(url, data=None, **kwargs):
        batches.append(data["chat_id"])
        return MagicMock(status_code=200, headers={})

    monkeypatch.setattr("requests.post", fake_post)
    chats = [f"c{i}" for i in range(120)]
    TelegramAdapter(token="t:t").paginate_send(chats, "x")

    assert len(batches) == 3
    assert len(batches[0].split(",")) == 50
    assert len(batches[-1].split(",")) == 20


def test_telegram_requires_token():
    with pytest.raises(ValueError):
        TelegramAdapter(token="")


def test_telegram_transport_error_returns_503(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("network down")

    monkeypatch.setattr("requests.post", boom)
    ok, status = TelegramAdapter(token="t:t").paginate_send(["c"], "x")
    assert (ok, status) == (False, 503)
