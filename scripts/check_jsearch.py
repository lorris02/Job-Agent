import httpx

from job_agent.config import Settings

JSEARCH_URL = "https://jsearch.p.rapidapi.com/search-v2"
QUERIES = (
    "junior software developer",
    "junior software engineer",
    "junior data analyst",
    "junior AI engineer",
)


def search(query: str, api_key: str) -> list[dict[str, object]]:
    """Return JSearch results for one query in Canada from the past week."""
    response = httpx.get(
        JSEARCH_URL,
        params={
            "query": query,
            "country": "ca",
            "date_posted": "week",
            "page": 1,
            "num_pages": 1,
        },
        headers={
            "X-RapidAPI-Key": api_key,
            "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
        },
        timeout=30.0,
    )
    response.raise_for_status()
    jobs: list[dict[str, object]] = response.json()["data"]["jobs"]
    return jobs


def main() -> None:
    """Print how many Canadian jobs each query returns, with a sample of each."""
    api_key = Settings().jsearch_api_key.get_secret_value()
    for query in QUERIES:
        jobs = search(query, api_key)
        print(f"\n{query}: {len(jobs)} jobs")
        for job in jobs[:5]:
            print(
                f"  - {job['job_title']} | {job['employer_name']} | "
                f"{job['job_city']}, {job['job_state']} | remote={job['job_is_remote']}"
            )


if __name__ == "__main__":
    main()
