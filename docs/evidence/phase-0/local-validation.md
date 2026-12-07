# P0 Local Validation

**Run dates:** 2026-12-06 to 2026-12-07 (Asia/Calcutta)
**Host:** Windows, Python 3.13.18
**Tooling:** uv 0.13.12, downloaded into the task `work/` directory; no machine-wide configuration changed.

## Results

| Check | Result | Evidence |
|---|---|---|
| `uv lock --check` | Passed; 50 packages resolved and lock metadata matched | `uv.lock` |
| `uv run --locked ruff check .` | Passed: “All checks passed!” | `static-checks.txt` |
| `uv run --locked mypy --strict` | Passed: no issues in 5 source files | `static-checks.txt` |
| `uv run --locked pytest --cov=put --cov-report=term-missing --cov-report=xml:coverage.xml --junitxml=junit.xml` | **35 passed**, no collection errors; 100% coverage (53 statements, 2 branches) | `junit.xml`, `coverage.xml` |
| `uv run --locked python -m compileall -q src tests` | Passed | `compile-import-smoke.txt` |
| Import smoke for `put.platform.base` and `put.platform.fake` | Passed | `import-smoke.txt` |
| `uv run --locked bandit -r src/put` | Passed: 74 lines scanned, no issues | `static-checks.txt` |
| `uv run --locked pip-audit --skip-editable` | Passed: no known vulnerabilities; local editable project skipped | `pip-audit.txt` |
| `actionlint` on `.github/workflows/ci.yml` | Passed with actionlint v1.7.12 | `workflow-lint.txt` |
| Gitleaks v8.30.1 | Passed against project files, excluding `.git` and ignored `.venv`; no leaks found | `gitleaks-local.txt`, `gitleaks.json` |
| Gitleaks v8.30.1 Git scan | Passed on the initial local commit (`071d314`); one commit scanned | `gitleaks-history.txt`, `gitleaks-history.json` |

## GitHub Actions

- GitHub Actions run [#40](https://github.com/Sandy32513/personal-usage-tracker/actions/runs/47812015555) passed on commit [`f19aae5`](https://github.com/Sandy32513/personal-usage-tracker/commit/f19aae5eeafe7f162831130068970e6e2eb4ba1d) on `v4-p0-foundation`: Windows and Ubuntu on Python 3.13 and 3.14, disposable MySQL 8.4 and 9.7 checks, and the repository secret scan all passed.
- Initial run [#39](https://github.com/Sandy32513/personal-usage-tracker/actions/runs/47808274192) failed before scanning secrets because the new V4 root commit had no parent for the action's Git revision range. The V4 branch was based on the existing `main` commit, preserving that branch unchanged; the final secret scan passed with no findings.

## Limits

- The V3 `main` branch is unchanged, so a green run on `main` is still pending. P0 exit also remains behind H6 owner approval.
- The local directory scan did not include Git history; the one-commit local Git scan did. The pinned GitHub Action remains configured to scan repository history when CI runs.
- The disposable MySQL service health checks are configured in CI but were not run locally.
- Python 3.14 was not run locally; it remains in the CI matrix.
- No E: volume, browser profile, owner MySQL, or Task Scheduler was accessed or configured.
- Neither the local checks nor the V4 branch CI complete P0. H6 approval and the main-branch CI gate are still required before P1.
