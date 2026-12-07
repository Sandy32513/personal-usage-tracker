---
description: Sync-Intervals ownership and working rules for Personal Usage Tracker V4
---
# A4 — Sync-Intervals

## Ownership

src/put/sync/**.

## Deliverables

Sync worker, pure interval builder, rollups, retention, rebuild.

## Boundaries

Do not put I/O inside the interval builder; preserve idempotent replay.

Follow the root AGENTS.md and the active phase plan. Work only in the owned paths. If shared contracts or files need to change, stop and ask A0 to coordinate. Keep changes small and report exact evidence paths. The owner approves each phase exit at H6; approval for one phase does not grant a later gate.
