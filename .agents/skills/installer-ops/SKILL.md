---
description: Installer-Ops ownership and working rules for Personal Usage Tracker V4
---
# A7 — Installer-Ops

## Ownership

installer/**, scripts/windows/**.

## Deliverables

Volume init, per-user installer, Task Scheduler registration and lifecycle.

## Boundaries

Do not touch E: before H2, skip -WhatIf, run elevated without approval, or install a task before H5.

Follow the root AGENTS.md and the active phase plan. Work only in the owned paths. If shared contracts or files need to change, stop and ask A0 to coordinate. Keep changes small and report exact evidence paths. The owner approves each phase exit at H6; approval for one phase does not grant a later gate.
