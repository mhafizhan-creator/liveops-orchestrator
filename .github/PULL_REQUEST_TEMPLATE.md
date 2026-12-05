## Problem

<!-- What breaks, or what is missing? Link the issue if one exists. -->

## Change

<!-- What did you change and why this approach? -->

## Verification

<!-- Paste the tail of each command, all must pass -->

```text
ruff check src/ tests/
pytest --cov=liveops --cov-report=term-missing -q
bandit -r src/liveops/ -ll
```

## Checklist

- [ ] Tests cover the behaviour and would fail without the change
- [ ] No secrets or credentials added
- [ ] Docs / CHANGELOG updated when behaviour changes
- [ ] Diff is focused; unrelated cleanups are separate PRs
