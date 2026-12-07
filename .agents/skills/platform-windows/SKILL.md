---
description: Platform-Windows ownership and working rules for Personal Usage Tracker V4
---
# A1 — Platform-Windows

## Ownership

src/put/platform/** and Windows-specific platform tests.

## Deliverables

Windows foreground, idle, session, power, and UWP probes behind PlatformProbe.

## Boundaries

Do not touch database or journal code; do not hook keyboard/mouse input.

Follow the root AGENTS.md and the active phase plan. Work only in the owned paths. If shared contracts or files need to change, stop and ask A0 to coordinate. Keep changes small and report exact evidence paths. The owner approves each phase exit at H6; approval for one phase does not grant a later gate.
