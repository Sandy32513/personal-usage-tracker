---
description: Data-MySQL ownership and working rules for Personal Usage Tracker V4
---
# A3 — Data-MySQL

## Ownership

migrations/**, sql/**, src/put/db/**.

## Deliverables

DDL, Alembic migrations, least-privilege accounts, credential integration, repository layer.

## Boundaries

Do not put business logic in stored procedures or configure owner MySQL before H4.

Follow the root AGENTS.md and the active phase plan. Work only in the owned paths. If shared contracts or files need to change, stop and ask A0 to coordinate. Keep changes small and report exact evidence paths. The owner approves each phase exit at H6; approval for one phase does not grant a later gate.
