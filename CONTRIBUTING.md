# Contributing to LiveOps Orchestrator

Thanks for taking the time to contribute.

## Development setup

```bash
git clone https://github.com/mhafizhan-creator/liveops-orchestrator.git
cd liveops-orchestrator
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
python -m pip install -r requirements-dev.txt
```

## Before you open a pull request

```bash
ruff check src/ tests/
pytest --cov=liveops --cov-report=term-missing -q
bandit -r src/liveops/ -ll
```

All three must pass. The coverage gate is 60%; new behaviour should come with
tests that would fail without your change.

## Style

- Python 3.10+, type hints on public functions.
- `ruff` line length 100, import order enforced.
- Prefer small modules with a single responsibility; keep async code non-blocking.
- No placeholder assertions (`assert True`, `... or True`) — a test that cannot
  fail is not a test.
- Never commit secrets, tokens, or credentials. Read configuration from the
  environment.

## Commit messages

Conventional commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`.
One logical change per commit.

## Pull requests

- Describe the problem and the approach.
- Link the issue it closes, if any.
- Include the test output for the commands above.
- Keep the diff focused; unrelated cleanups belong in their own PR.
