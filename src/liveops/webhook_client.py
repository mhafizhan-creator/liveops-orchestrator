"""HTTP webhook client with exponential backoff and bearer-token support."""
from __future__ import annotations

import time
from typing import Any, Callable, Optional

import requests


class WebhookClientError(Exception):
    """Raised when delivery fails after every retry."""


def backoff_delay(
    attempt: int,
    base_delay: float = 0.5,
    backoff_factor: float = 2.0,
    max_delay: float = 8.0,
) -> float:
    """Delay before retry ``attempt`` (0-based), capped at ``max_delay``."""
    return min(max_delay, base_delay * (backoff_factor**attempt))


def retry_with_backoff(
    func: Callable[..., Any],
    max_retries: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 8.0,
    backoff_factor: float = 2.0,
    **kwargs: Any,
) -> Any:
    """Call ``func(**kwargs)`` with exponential backoff on transport errors."""
    last: Optional[Exception] = None
    for attempt in range(max_retries):
        try:
            return func(**kwargs)
        except requests.exceptions.RequestException as exc:
            last = exc
            if attempt == max_retries - 1:
                break
            time.sleep(backoff_delay(attempt, base_delay, backoff_factor, max_delay))
    raise WebhookClientError(f"failed after {max_retries} attempts: {last}") from last


def send_webhook_with_retry(
    url: str,
    payload: dict[str, Any],
    method: str = "POST",
    headers: Optional[dict[str, str]] = None,
    token: Optional[str] = None,
    max_retries: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 8.0,
) -> requests.Response:
    """POST a JSON payload with retries; ``token`` becomes a bearer header."""
    request_headers = {
        "Content-Type": "application/json",
        "User-Agent": "LiveOps-Orchestrator",
    }
    request_headers.update(headers or {})
    if token:
        request_headers["Authorization"] = f"Bearer {token}"

    def execute() -> requests.Response:
        return requests.request(
            method.upper(),
            url=url,
            json=payload,
            headers=request_headers,
            timeout=10.0,
        )

    return retry_with_backoff(
        execute,
        max_retries=max_retries,
        base_delay=base_delay,
        max_delay=max_delay,
    )


__all__ = ["WebhookClientError", "backoff_delay", "retry_with_backoff", "send_webhook_with_retry"]
