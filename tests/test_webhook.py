"""Tests for signature verification, origin allow-listing and sanitising."""
import hashlib
import hmac

import pytest

from liveops.webhook_server import (
    build_audit_entry,
    normalize_event,
    validate_origin,
    verify_signature,
)


def test_verify_signature_dev_mode_without_secret(monkeypatch):
    monkeypatch.delenv("WEBHOOK_SECRET", raising=False)
    assert verify_signature(b"{}", "") is True


def test_verify_signature_requires_match(monkeypatch):
    monkeypatch.setenv("WEBHOOK_SECRET", "s3cret")
    payload = b'{"a":1}'
    good = hmac.new(b"s3cret", payload, hashlib.sha256).hexdigest()
    assert verify_signature(payload, good) is True
    assert verify_signature(payload, "deadbeef") is False
    assert verify_signature(payload, "") is False


def test_origin_allowlist(monkeypatch):
    monkeypatch.setenv("WEBHOOK_ALLOWED_HOSTS", "example.com,ops.local")
    assert validate_origin("example.com:443") is True
    assert validate_origin("evil.test") is False
    monkeypatch.delenv("WEBHOOK_ALLOWED_HOSTS")
    assert validate_origin("evil.test") is True


def test_normalize_strips_control_chars_and_pads():
    raw = {" level ": "P1\x00", "nested": {"msg": "a\x07b"}, "list": ["ok\x01"]}
    clean = normalize_event(raw)
    assert clean["level"] == "P1"
    assert clean["nested"]["msg"] == "ab"
    assert clean["list"] == ["ok"]


def test_normalize_keeps_non_strings():
    assert normalize_event({"n": 3, "ok": True, "none": None}) == {
        "n": 3,
        "ok": True,
        "none": None,
    }


def test_normalize_rejects_non_object():
    with pytest.raises(TypeError):
        normalize_event(["nope"])


def test_build_audit_entry():
    assert build_audit_entry("e1", None) == {"event_id": "e1", "signature_present": False}
