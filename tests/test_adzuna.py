import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx

from job_agent.adapters.adzuna import RESULTS_PER_PAGE, AdzunaSource

FIXTURE = Path(__file__).parent / "fixtures" / "adzuna_search.json"
Handler = Callable[[httpx.Request], httpx.Response]


def load_fixture() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return data


def make_source(handler: Handler, max_pages: int = 3) -> AdzunaSource:
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return AdzunaSource(app_id="test-id", app_key="test-key", max_pages=max_pages, client=client)


def test_fetch_maps_results_to_postings() -> None:
    data = load_fixture()
    source = make_source(lambda request: httpx.Response(200, json=data))

    postings = source.fetch("software developer")

    first = data["results"][0]
    assert len(postings) == len(data["results"])
    assert postings[0].source == "adzuna"
    assert postings[0].source_id == first["id"]
    assert postings[0].title == first["title"]
    assert postings[0].company == first["company"]["display_name"]


def test_fetch_sends_search_params() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=load_fixture())

    make_source(handler).fetch("software developer")

    params = requests[0].url.params
    assert requests[0].url.path.endswith("/search/1")
    assert params["what"] == "software developer"
    assert params["where"] == "Ontario"
    assert params["max_days_old"] == "1"


def test_fetch_stops_at_max_pages() -> None:
    full_page = {"results": [load_fixture()["results"][0]] * RESULTS_PER_PAGE}
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=full_page)

    postings = make_source(handler, max_pages=2).fetch("data analyst")

    assert len(requests) == 2
    assert len(postings) == 2 * RESULTS_PER_PAGE


def test_missing_company_becomes_unknown() -> None:
    result = dict(load_fixture()["results"][0])
    del result["company"]
    source = make_source(lambda request: httpx.Response(200, json={"results": [result]}))

    assert source.fetch("software developer")[0].company == "Unknown"
