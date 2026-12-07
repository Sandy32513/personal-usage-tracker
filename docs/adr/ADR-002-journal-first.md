# ADR-002: The journal is the source of truth

- **Status:** Accepted for V4.0 foundation
- **Context:** A database outage, volume outage, or process restart must not make the database the only copy of accepted events.
- **Decision:** Append events to a durable, checksummed local journal before database sync. MySQL is a derived and rebuildable store. An event is accepted after journal append. Group commit may leave up to the documented one-second power-loss window. If E: and the C: spool are both full, visibly pause capture and alert; never silently discard accepted events. Record the paused interval as a capture gap after storage recovers.
- **Consequences:** “Zero loss” applies to accepted journaled events within the stated power-loss boundary. It does not promise continuous capture while all storage is exhausted. P1 must implement backpressure and gap reporting, and P2 must make replay and checkpoints idempotent.
- **Evidence:** Owner selected stop-and-alert behavior on 2026-12-06. Journal durability and recovery tests remain future evidence.
