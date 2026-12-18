"""Tests for the shared HTTP client helpers."""

import httpx
import pytest

from job_agent.http_client import get_with_retry

URL = "https://example.com/jobs"


class FakeServer:
    """Answers each request with the next status in a list and counts the calls."""

    def __init__(self, statuses: list[int]) -> None:
        """Store the statuses to answer with, in order."""
        self.statuses = statuses
        self.calls = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        """Return the next status, repeating the last one when the list runs out."""
        status = self.statuses[min(self.calls, len(self.statuses) - 1)]
        self.calls += 1
        return httpx.Response(status, request=request)


def make_client(server: FakeServer) -> httpx.Client:
    """Build a client whose calls go to the fake server."""
    return httpx.Client(transport=httpx.MockTransport(server))


def test_retries_server_error_then_succeeds() -> None:
    """A 503 is retried once and the 200 that follows is returned."""
    server = FakeServer([503, 200])
    waits: list[float] = []

    response = get_with_retry(make_client(server), URL, sleep=waits.append)

    assert response.status_code == 200
    assert server.calls == 2
    assert waits == [1.0]


def test_gives_up_after_all_attempts() -> None:
    """A 429 on every try raises after 3 calls, with the wait doubling between them."""
    server = FakeServer([429])
    waits: list[float] = []

    with pytest.raises(httpx.HTTPStatusError):
        get_with_retry(make_client(server), URL, sleep=waits.append)

    assert server.calls == 3
    assert waits == [1.0, 2.0]


def test_does_not_retry_client_error() -> None:
    """A 404 raises straight away, because trying again won't fix it."""
    server = FakeServer([404])
    waits: list[float] = []

    with pytest.raises(httpx.HTTPStatusError):
        get_with_retry(make_client(server), URL, sleep=waits.append)

    assert server.calls == 1
    assert waits == []


def test_retries_network_error() -> None:
    """A dropped connection is retried and the next good response is returned."""
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) == 1:
            raise httpx.ConnectError("connection refused", request=request)
        return httpx.Response(200)

    client = httpx.Client(transport=httpx.MockTransport(handler))

    response = get_with_retry(client, URL, sleep=lambda _seconds: None)

    assert response.status_code == 200
    assert len(calls) == 2
