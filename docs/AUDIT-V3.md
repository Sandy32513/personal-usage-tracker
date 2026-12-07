## 1. Audit of V3 (old repository)

### 1.1 Scope, method, limits

I cloned `main` (commit `789c62c`, 18 commits, last dated 24 Apr 2026) read-only and read all application code (about 3,400 lines of Python), the installer scripts, the SQL schema, CI and docs. I then **ran** the platform-independent parts in a sandbox: `py_compile`, AST checks, the queue and validator with real inputs, and pytest collection. Evidence tags: **\[RUN\]** reproduced by execution, **\[READ\]** from reading the code, **\[DOC\]** documentation contradicts code.

**Limits:** the code depends on Windows-only libraries (`win32gui`, `pyodbc`), so I could not run capture or the E2E tests end to end. GitHub’s API rate-limited me, so **I could not see whether the Actions pipeline is green.** Items marked \[READ\] should be confirmed on Windows.

### 1.2 Claims versus reality

| V3 claim (README / BUGS.md) | What I found | Tag |
| --- | --- | --- |
| “Production-ready, 80/100, all critical and high issues resolved” | The score is self-assigned inside the repo. `app/service/windows_service.py` raises `IndentationError` (line 171), so the service cannot load. | RUN |
| “C4: schema validation fails fast on startup” | `SQLServerDB` defines `test_connection` twice. The second one (only `SELECT GETDATE()`) overrides the schema check, so the fix is dead code. | RUN |
| “\~1000 events/sec” | The worker claims 10 events, then sleeps 10 s. The ceiling is about **1 event/s**. | RUN |
| “5 retries with exponential backoff” | The worker always calls `schedule_retry(id, 0)`. A failing row stays `pending` at `retry_count=1` forever (20 attempts reproduced). | RUN |
| “17 E2E tests, \~60% coverage” | The E2E module has 18 tests. Of 119 test functions overall, **14 of 15 modules fail to collect** (`ModuleNotFoundError` for `src`, `usage_tracker`, `shift_manager`, `report_generator`, `scripts`). The E2E module fails on Linux only because of Windows dependencies. | RUN |
| “UTC everywhere (H5 fixed)” | The queue uses naive local `datetime.now()`. The browser tracker compares local `now()` to Chrome’s UTC epoch. The exporter names files by local date but queries in UTC. | READ |
| “Atomic enqueue (check + insert in lock)” | The `INSERT` runs after the lock is released. `get_stats()` scans the whole table on every enqueue. | RUN |
| “Health endpoint: `?api_key=`” | The code accepts only `Authorization: Bearer`. | DOC |
| “Production installer” | It registers a PyInstaller exe with `sc.exe` and no arguments. `app/main.py` is not a service host (it defaults to legacy “combined” mode), so the Service Control Manager would time out. It also calls `build_exe.spec`, which is not in the repo. | READ |

### 1.3 Findings

| ID | Severity | Finding | Tag | V4 response |
| --- | --- | --- | --- | --- |
| F01 | Critical | `windows_service.py` does not compile (mixed indentation in `main`). The “production” service path is dead. | RUN | No pywin32 service. CI gate: compile and import smoke test. |
| F02 | Critical | Installer wiring cannot start the service (see 1.2). | READ | Per-user agent via Task Scheduler; installer tested on a Windows CI runner. |
| F03 | Critical | IPC race: `self.running` is set to `True` *after* the listener thread starts (`windows_service.py`, `app/main.py`). The accept loop can exit at once, so agent events are never received. | READ | Single-process pipeline; no ingest IPC. |
| F04 | Critical | Web events are rejected. Chrome’s `visit_duration` is in microseconds, but the validator caps `duration_seconds` at 86,400. A 5 s visit (5,000,000) fails validation. | RUN | Normalize units at capture; tests use real Chrome and Firefox fixtures. |
| F05 | Critical | In any UTC+ timezone, web capture returns nothing. The cutoff is local `now()` versus Chrome’s UTC clock: **5.5 h in the future at UTC+05:30.** | RUN | Cursor on `visits.id` (monotonic), UTC only. |
| F06 | Critical | **App usage time is always 0.** The tracker emits only “window changed” samples, with no duration, no idle detection and no close events. `sp_GetAppUsageStats` sums zeros. | RUN | Event model with idle, lock, sleep and heartbeat, plus a deterministic interval builder. |
| F07 | High | Poison events retry forever (retry counter never advances). | RUN | Persisted attempt counter and a quarantine lane. |
| F08 | High | Throughput ceiling is about 1 event/s, and browser scans can produce up to 100 rows per 30 s. | RUN | Batched sync (500 events or 2 s). |
| F09 | High | No event IDs, so delivery is at-least-once with duplicates. Stale `processing` rows are re-queued after 5 min even if the DB commit succeeded. | READ | UUIDv7 event IDs, a unique key, and checkpoint-in-transaction. |
| F10 | High | Agent fallback replay truncates the file after replay even when some lines were dropped, and races with concurrent appends. | READ | Sealed, checksummed journal segments; never truncate in place. |
| F11 | High | Unauthenticated TCP ingest on `127.0.0.1:8766`: any local process or user can inject events. One socket per event; no user identity. | READ | No network ingest. CLI control uses an ACL-protected named pipe. |
| F12 | High | Credentials: I could not find `win32cred.CredCredential` in pywin32 (it exposes `CredRead`/`CredWrite`), so the Credential Manager path likely fails. Credential Manager is per account, but the service runs as NETWORK SERVICE. The password also sits in the ODBC string. | READ | Per-user Credential Manager via `keyring`; least-privilege DB user. |
| F13 | High | Privacy: raw window titles and URLs are stored first and redacted later. Redaction is partial (URL paths untouched; sensitive query keys are replaced by a constant key). | READ | Redact in the agent before anything is persisted. |
| F14 | Medium | The agent task runs elevated (`RunLevel Highest`) for a passive observer. | READ | Run as the normal user, never elevated. |
| F15 | Medium | `config.py` has import-time side effects (raises if `DB_PASSWORD` is unset; creates directories). It also hard-codes ODBC Driver 17. | READ | Config is loaded explicitly and validated. |
| F16 | Medium | Two diverging `UsageTrackerAgent` classes (`agent.py` and `app/main.py`); one validates, one does not. | READ | One entry point. |
| F17 | Medium | Completed rows count against `MAX_QUEUE_SIZE` (1M) until a 30-day cleanup, and every enqueue does a full-table count. | READ | Journal quotas; no counting on the hot path. |
| F18 | Medium | The exporter re-dumps the whole 90-day window every 10 min. | READ | Incremental, date-partitioned exports. |
| F19 | Medium | Schema: a column named `timestamp`, `sp_` procedure prefix, procedures created only `IF NOT EXISTS` (no upgrade path), no device column, no migrations. | READ | Alembic migrations, versioned schema, device-aware tables. |
| F20 | Medium | Pydantic v1-style `@validator` on pydantic ≥ 2.5 (deprecated). Chrome history is copied into `%TEMP%` without protection. | READ | Pydantic v2 `field_validator`; private 0700 temp dir. |
| F21 | Medium | `pytest.ini` ignores 9 files from older code lines and sets `testpaths = .`. The CI test job should fail on a clean checkout (unconfirmed, see limits). | RUN | CI fails on collection errors. |
| F22 | Low | About 90 KB of self-authored audit and sign-off markdown for about 3,400 lines of code. None of it is evidence. | READ | Evidence bundles are CI artifacts, not prose. |

### 1.4 Worth keeping (as ideas)

Splitting capture from storage. Writing to a durable local queue before the database. CSV formula-injection protection. A circuit breaker around the database. Validation at the boundary. Intent to store UTC. Daily CSV export.

### 1.5 Root causes become V4 design rules

1. **Evidence over assertion.** No readiness claim without a green CI run and its artifacts.
2. **Journal first.** Durability is decided before any network or database call.
3. **Every event has an identity** (UUIDv7 + device + sequence), so every stage is idempotent.
4. **Model time deliberately:** UTC `DATETIME(6)`, a monotonic clock, a boot ID, and explicit intervals.
5. **One process, one pipeline.** No unauthenticated IPC.
6. **Privacy at the edge.** Redact before persisting.
7. **Tests target code that exists.** CI fails on collection errors. Browser parsing is tested against synthetic fixtures that match real browser formats.
8. **Docs describe what is.** Health claims come from `put doctor`, not prose.
