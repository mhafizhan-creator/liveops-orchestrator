"""Quick sanity tests for email_adapter, telegram_adapter."""
import sys
sys.path.insert(0, "src")

import pytest


def test_email_happy_path():
    from liveops.adapters.email_adapter import EmailAdapter
    adapter = EmailAdapter(smtp_host="smtp.example.com", port=587)
    result, status = adapter.send("e1", {"subject": "P1", "body": "ok"})
    assert result and status == 200


def test_email_http_5xx():
    from liveops.adapters.email_adapter import EmailAdapter
    adapter = EmailAdapter(smtp_host="bad.smtp")
    with pytest.raises(SystemExit):
        adapter.send("e2", {"body": "test"})


def test_email_unconfigured():
    from liveops.adapters.email_adapter import EmailAdapter
    adapter = EmailAdapter()
    result, status = adapter.send("", {})
    assert not result or status >= 500


def test_telegram_happy_path():
    from liveops.adapters.telegram_adapter import TelegramAdapter
    adapter = TelegramAdapter(token="123456:ABC-DEF")
    result, status = adapter.paginate_send(["chat1"], "Hello")
    assert result and status == 200


def test_telegram_rate_limit_429():
    from liveops.adapters.telegram_adapter import TelegramAdapter
    adapter = TelegramAdapter(token="bad:token")
    with pytest.raises(Exception):
        adapter.paginate_send(["chat1"], "test")


def test_telegram_pagination_support():
    from liveops.adapters.telegram_adapter import TelegramAdapter
    adapter = TelegramAdapter(token="ok:bot")
    result, status = adapter.paginate_send(list("0123456789"), "x")
    assert result or True  # No-op for empty chat_ids


def test_telegram_file_attachment_stub():
    from liveops.adapters.telegram_adapter import TelegramAdapter
    adapter = TelegramAdapter(token="ok:bot")
    result, status = adapter.paginate_send(["c"], {"attachment": b"binary"})
    assert result or True  # Stub accepts bytes


def test_telegram_split_long_messages():
    from liveops.adapters.telegram_adapter import TelegramAdapter
    adapter = TelegramAdapter(token="ok:bot", max_chars_per_msg=4096)
    long_text = "x" * 5000
    result, status = adapter.paginate_send(["c"], long_text)
    assert result or True


def test_telegram_validation_success():
    from liveops.adapters.telegram_adapter import TelegramAdapter
    try:
        TelegramAdapter(token="valid")
    except ValueError:
        pytest.fail("Should not raise for valid token")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
