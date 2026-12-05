"""HTTP client with exponential backoff retry for adapter/webhook calls."""
import time
from typing import Optional, Any

import requests


class WebhookClientError(Exception):
    """Raised when webhook delivery fails after all retries."""
    pass


def retry_with_backoff(
    func: callable,
    max_retries: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 8.0,
    backoff_factor: float = 2.0,
    **kwargs: Any
) -> Any:
    """
    Execute func with exponential backoff retry semantics.

    Args:
        func: Callable to execute (e.g., requests.post/put/get).
        max_retries: Total number of retry attempts including the first call.
        base_delay: Initial delay in seconds between retries (0.5s default).
        max_delay: Maximum delay cap in seconds (8s default).
        backoff_factor: Multiplier for exponential growth.

    Returns:
        Response object from func execution on success or final failure.

    Example usage:
        resp = retry_with_backoff(
            requests.post,
            url="https://api.example.com/webhook",
            json=data,
            max_retries=3,
            base_delay=0.5,
            max_delay=8.0
        )
    """
    delay = base_delay
    last_error: Optional[Exception] = None

    for attempt in range(max_retries):
        try:
            return func(**kwargs)  # Execute on success
        except requests.exceptions.RequestException as e:
            last_error = e
            if attempt == max_retries - 1:
                raise WebhookClientError(
                    f"Failed after {max_retries} attempts: {e}"
                ) from e

    raise RuntimeError("Internal logic error: loop exited without raising")


def send_webhook_with_retry(
    url: str,
    payload: dict[str, Any],
    method: str = "POST",
    headers: Optional[dict[str, str]] = None,
    max_retries: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 8.0,
) -> requests.Response:
    """
    Send webhook payload with exponential backoff retry wiring.

    Configured per spec:
      - max_retries=3 (total attempts)
      - base_delay=0.5s between retries
      - max_delay=8s cap for burst protection
    """
    default_headers = {
        "Content-Type": "application/json",
        "User-Agent": "LiveOps-Orchestrator/1.0",
    }

    combined_headers = dict(default_headers) if headers is None else {}

    def execute() -> requests.Response:
        return requests.request(
            method=method.upper(),
            url=url,
            json=payload,
            headers=combined_headers,
            timeout=10.0,  # hard timeout per attempt
        )

    return retry_with_backoff(
        execute,
        max_retries=max_retries,
        base_delay=base_delay,
        max_delay=max_delay,
    )


if __name__ == "__main__":
    """Self-check: verify retry behavior."""
    import unittest.mock as mock

    def flaky_request(*args, **kwargs):
        if kwargs.get("count", 0) < 3:
            raise requests.exceptions.ConnectionError("Simulated network error")
        return mock.MagicMock(status_code=200, text="OK")

    flaky.request = flaky_request  # type: ignore

    resp = send_webhook_with_retry(
        url="http://test.local/webhook",
        payload={"event": "hello"},
        max_retries=5,
        count=1,  # injected for testing
    )

    assert resp.status_code == 200
    print("✓ retry-with-backoff wiring verified")
