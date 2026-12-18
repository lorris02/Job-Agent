"""Shared HTTP helpers: one client setup and a GET that retries."""

import time
from collections.abc import Callable, Mapping

import httpx

TIMEOUT_SECONDS = 15.0
RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})


def make_client() -> httpx.Client:
    """Return an httpx client with the project's timeout."""
    return httpx.Client(timeout=TIMEOUT_SECONDS)


def get_with_retry(
    client: httpx.Client,
    url: str,
    *,
    params: Mapping[str, str | int] | None = None,
    headers: Mapping[str, str] | None = None,
    attempts: int = 3,
    backoff_seconds: float = 1.0,
    sleep: Callable[[float], None] = time.sleep,
) -> httpx.Response:
    """Send a GET and retry on network errors and on 429 or 5xx responses.

    The wait between tries starts at backoff_seconds and doubles each time.

    Args:
        client: The httpx client to send with.
        url: The address to call.
        params: Query string values.
        headers: Request headers.
        attempts: How many tries in total.
        backoff_seconds: The first wait between tries.
        sleep: The function used to wait, swapped out in tests.

    Returns:
        The successful response.

    Raises:
        ValueError: attempts is less than 1.
        httpx.HTTPStatusError: The last response was still an error.
        httpx.TransportError: The last try failed at the network level.
    """
    if attempts < 1:
        raise ValueError("attempts must be at least 1")
    for attempt in range(1, attempts + 1):
        try:
            response = client.get(url, params=params, headers=headers)
        except httpx.TransportError:
            if attempt == attempts:
                raise
        else:
            if response.status_code not in RETRY_STATUSES or attempt == attempts:
                response.raise_for_status()
                return response
        sleep(backoff_seconds * 2 ** (attempt - 1))
    raise RuntimeError("retry loop ended without a result")
