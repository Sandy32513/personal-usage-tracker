# ADR-006: UUIDv7 event identity

- **Status:** Accepted for V4.0 foundation
- **Context:** Journal replay and database sync must be idempotent, ordered per device, and diagnosable across process restarts.
- **Decision:** Each event has a UUIDv7 event ID, a stable per-install device UUID, a per-device increasing sequence number, and a boot-session ID. Python 3.14's `uuid.uuid7()` may be used on 3.14; Python 3.13 needs a small tested UUIDv7 implementation or compatibility layer.
- **Consequences:** UUID uniqueness does not replace sequence checks. IDs, sequence recovery, and duplicate replay behavior need tests in P1/P2.
- **Evidence:** Contract-level format is covered by the P0 schema; event generation and recovery remain future work.
