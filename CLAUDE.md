# Job Agent

Finds junior tech jobs (Ontario, remote Canada, remote worldwide), filters out ones I can't apply to, dedups them, and scores the rest against my resume with Claude Haiku. Results show on a FastAPI + htmx dashboard.

## Layout

- `src/job_agent/adapters/`: one file per job source, all following the contract in `base.py`
- `src/job_agent/pipeline/`: normalize, filters, dedup, score
- `src/job_agent/db/`: `schema.sql` and queries
- `src/job_agent/web/`: FastAPI app, templates, static CSS
- `scripts/`: one-off scripts
- `tests/`, `evals/`

## Commands

- Install: `pip install -e ".[dev]"`
- Lint and format: `ruff check --fix . && ruff format .`
- Types: `mypy src`
- Tests: `pytest`
- All checks: `pre-commit run --all-files`

## Code rules

- Industry best practices only.
- Type hints on everything. mypy strict must pass.
- Lint rules instead of comments. Docstrings follow the Google style.
- HTML: semantic elements.
- CSS: BEM naming, the right selectors, good typography, a sound box model.
- Secrets only in `.env`, never in code.

## Working style

- I build. Explain each file before writing it, so I can check and understand it before i paste it.
- Commit messages are short and simple, like "Add jsearch adapter".
- Never add Claude as a co-author on commits.
