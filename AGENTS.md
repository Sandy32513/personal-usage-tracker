# AGENTS.md — Personal Usage Tracker V4

## Source of truth

Read `docs/PRD.md`, `docs/TRD.md`, `docs/ROADMAP.md`, `docs/adr/`, `docs/security/threat-model.md`, and `schemas/event.v1.json`. If code and docs disagree, stop and write an ADR. Never diverge silently.

## Hard rules

1. Never read, modify, delete, or clone the old V3 repository. Use only `docs/AUDIT-V3.md` for its findings.
2. Never run diskpart, format, Format-Volume, Clear-Disk, Remove-Partition, manage-bde except `-status`, DROP DATABASE, TRUNCATE on a non-test database, recursive deletion outside the workspace or temp directories, or elevated commands without explicit written human approval in chat.
3. Until H2 is approved, do not access E:. Later writes to E: are limited to `E:\PersonalUsageTracker\` and approved code paths; run the initialization script with `-WhatIf` first and wait for approval.
4. Never access real browser history until H3. Use synthetic fixtures only. Redact before any persistence or logging.
5. Never install/configure the owner's MySQL until H4, create a Task Scheduler task until H5, or claim a phase exit before H6.
6. Do not put secrets in code, logs, tests, sample config, or commits. Later database credentials use per-user Credential Manager via `keyring` and a least-privilege account.
7. No keyboard or mouse hooks, screenshots, clipboard capture, stealth mode, or network listeners. Reading the last-input timestamp is allowed.
8. The visible owner-controlled agent runs as the normal user. Keep V4.0 single-device and local MySQL on loopback.
9. No success claim without command output, an actual CI run, or an artifact path. “Should work” is not evidence.
10. Tests must collect cleanly. Never weaken or delete a test to pass. Do not invent APIs; verify library behavior from primary documentation or a focused test.
11. Work only inside assigned file ownership. One worker per worktree/branch if concurrent; parallelize only disjoint paths. Ask A0 before shared-file edits.
12. A journaled event is accepted after append. Storage exhaustion pauses capture visibly; it must not silently discard accepted events. A capture gap is reported after recovery. The specified one-second group-commit power-loss window remains a documented risk.
13. Keep browser fixtures synthetic. The handling of temporary browser snapshots is unresolved; do not read real profiles until a compliant method or an explicit exception is approved.

## Definition of done

- `ruff` and `mypy --strict` pass; all tests pass with no collection errors.
- Core/privacy/sync coverage is at least 90% when those modules are implemented.
- Update ADRs or docs for behavior changes.
- Save evidence under `docs/evidence/phase-<N>/`.
- A phase exits only after its required evidence and human H6 approval.

## Stack

Python 3.13 (CI also checks 3.14), `uv`, pytest, Hypothesis, SQLAlchemy 2 Core, Alembic, Pydantic v2, `mysql-connector-python`, `keyring`, Typer, and pystray. MySQL 9.7 LTS is the target; MySQL 8.4 LTS is also tested in CI.

## Style

Type hints throughout. Pure functions for logic, I/O at edges. Aware UTC datetimes only; MySQL `DATETIME(6)`. No import-time work, duplicate definitions, or string-built SQL.
