---
description: Core-Journal ownership and working rules for Personal Usage Tracker V4
---
# A2 — Core-Journal

## Ownership

src/put/core/** and schemas/**; P0 also owns examples/events/** and the agreed fake-probe contract.

## Deliverables

Event envelope, identities, clocks, journal, spool, Guardian, quota.

## Boundaries

Do not touch MySQL implementation; do not persist before privacy processing.

Follow the root AGENTS.md and the active phase plan. Work only in the owned paths. If shared contracts or files need to change, stop and ask A0 to coordinate. Keep changes small and report exact evidence paths. The owner approves each phase exit at H6; approval for one phase does not grant a later gate.
