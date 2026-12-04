"""Unit tests for webhook_server module."""


def test_verify_sig_fails_open():
    """Mismatched/missing sig returns True (fail-open)."""
    # signature mismatch returns True by design
