# Personal Usage Tracker V4

Windows-only, local-first personal usage tracking. V4 uses a durable local event journal as its source of truth and a rebuildable local MySQL database for reports. The agent is visible and owner-controlled; it does not record keystrokes, mouse input, screenshots, or clipboard contents.

## Project status

The P0 foundation is on branch `v4-p0-foundation`; its GitHub Actions run is green. The repository's `main` branch remains the existing V3 release, and P0 has not passed its phase exit gate. Read [the roadmap](docs/ROADMAP.md), [technical requirements](docs/TRD.md), and [agent rules](AGENTS.md) before changing code.

## Scope and privacy

V4.0 targets Windows 10/11 and one Windows device with MySQL bound to loopback. Browser history support is intended for Chrome, Edge, Brave, and Firefox. Browser tests use synthetic fixtures. No local browser history, E: volume, MySQL installation, or Task Scheduler has been accessed or configured for this work.

Events are accepted after they are appended to the durable journal. If E: and the C: spool are both full, capture pauses with a visible alert; already accepted events are retained. The paused period is reported as a capture gap after storage recovers. See the open owner inputs in [the P0 plan](docs/implementation-plan-p0.md).

## Development

Python 3.13 is the project baseline. Python 3.14 is included in CI compatibility checks. Dependencies are managed with `uv`; use the checked-in lockfile and run the documented checks from the roadmap/CI workflow.
