---
description: Shared safety and quality rules for every Personal Usage Tracker V4 agent
---
# Shared V4 Agent Rules

- Use the supplied blueprint and phase plan as source material. Never open, clone, modify, or delete the old V3 repository.
- Never access E: before H2; before writing there, show and review `-WhatIf`. Never read real browser history before H3, configure the owner's MySQL before H4, create a Task Scheduler task before H5, or claim a phase exit before H6.
- No elevated operations without written owner approval. No network listeners, keyboard or mouse hooks, screenshots, clipboard capture, or stealth mode.
- Redact before persistence or logging. Keep fixtures synthetic and secrets out of source, logs, examples, tests, and commits.
- Keep the local database loopback-only for confirmed single-device V4.0. The durable journal is the source of truth; accepted means appended. On storage exhaustion, pause visibly, retain accepted events, and report the gap after recovery.
- Use Python 3.13+, `uv`, ruff, mypy strict, pytest, and immutable full-SHA GitHub Action pins. CI may use synthetic data and disposable MySQL services only.
- Work only in assigned paths. For concurrent contributors use separate branches/worktrees and disjoint ownership. Never revert another contributor's work.
- Tests must collect cleanly. Never delete or weaken a test to get a green result. No success claim without actual command output, CI, or an artifact.
