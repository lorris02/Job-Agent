from typing import Any

import httpx

from job_agent.config import Settings

ADZUNA_URL = "https://api.adzuna.com/v1/api/jobs/ca/search/1"
QUERIES = (
    "software developer",
    "software engineer",
    "data analyst",
    "AI engineer",
)


def search(query: str, app_id: str, app_key: str) -> tuple[int, list[dict[str, Any]]]:
    """Return the total match count and the first page of Adzuna results for one query."""
    response = httpx.get(
        ADZUNA_URL,
        params={
            "app_id": app_id,
            "app_key": app_key,
            "what": query,
            "max_days_old": 7,
            "results_per_page": 10,
        },
        timeout=30.0,
    )
    response.raise_for_status()
    data = response.json()
    count: int = data["count"]
    jobs: list[dict[str, Any]] = data["results"]
    return count, jobs


def main() -> None:
    """Print how many Canadian jobs each query matches on Adzuna in the past week."""
    settings = Settings()
    app_key = settings.adzuna_app_key.get_secret_value()
    for query in QUERIES:
        count, jobs = search(query, settings.adzuna_app_id, app_key)
        print(f"\n{query}: {count} total")
        for job in jobs[:5]:
            company = job["company"]["display_name"]
            location = job["location"]["display_name"]
            print(f"  - {job['title']} | {company} | {location}")


if __name__ == "__main__":
    main()
