## 3. Architecture

### 3.1 Principles

The eight rules in 1.5 apply. In short: **journal first**, **idempotent everywhere**, **privacy at the edge**, **one process**, **no network listeners**, and **degrade, never drop**.

### 3.2 System view

```
 Windows user session (normal user, not elevated)
 +---------------------------------------------------------------------------------+
 |  put-agent.exe  (one process; tray icon always visible)                         |
 |                                                                                 |
 |  Probes --> Privacy --> Event   --> Journal ----> Sync worker --> MySQL 9.7     |
 |  (per OS)   pipeline    factory     writer        + intervals     (D:\ or C:\)  |
 |                                       |                                         |
 |                        E:\PersonalUsageTracker\journal   (fallback: C: spool)   |
 |                                       ^                                         |
 |  Volume Guardian -- watches E: (GUID, lock state, free space) --+               |
 |  Control pipe (current user only) <-- put CLI / tray menu                       |
 +---------------------------------------------------------------------------------+
  Browser history files (read-only snapshots) --> Browser readers --> Privacy pipeline
```

### 3.3 Components

| Component | Responsibility | Rule it enforces |
| --- | --- | --- |
| Platform probes | Foreground app, idle, session and power signals, process info | One interface (`PlatformProbe`) per OS; a fake implementation for tests |
| Browser readers | Snapshot and read Chromium and Firefox history | Cursor on row ID, UTC only, units normalized |
| Privacy pipeline | Capture policy, URL normalization, PII scrub | Runs before anything is persisted |
| Event factory | UUIDv7 ID, per-device sequence, boot ID, wall and monotonic clocks | Every event has an identity |
| Journal writer | Append-only segments with CRC, group-commit fsync, sealing | The durability boundary |
| Volume Guardian | Tracks E: health and switches between E: and the C: spool | Degrade, never drop |
| Sync worker | Batches journal lines into MySQL with a checkpoint in the same transaction | Effectively-once delivery |
| Interval builder | Turns events into usage intervals (pure function) | Deterministic and replayable |
| Maintenance jobs | Rollups, compression, retention, quota pruning | All bounded and audited |
| Control server | Named pipe for `put` CLI and tray (ACL: current user) | No TCP listener |
| `put` CLI | Status, doctor, reports, export, purge, rebuild, backup | Claims come from checks, not prose |
| Tray UI | Pause and resume, open logs, status colour | Always visible |

### 3.4 Failure behavior

| Scenario | Behavior | Data loss |
| --- | --- | --- |
| Agent killed (kill -9, crash) | On restart the journal tail is verified and repaired; OS cache survives a process kill | None |
| Sudden power loss | Group commit (1 s or 64 events) bounds the window | At most 1 s |
| MySQL down or slow | Journaling continues; sync retries with jittered backoff; backlog drains later | None |
| E: missing, locked or full | Guardian switches to the C: spool; drains to E: when healthy | None |
| Wrong volume at the expected letter | Marker or GUID mismatch: refuse to write there; spool and alert | None |
| Clock jump (NTP, manual) | Builder uses monotonic deltas inside a boot; event flagged | None |
| Corrupt journal line | Moved to `quarantine/`; processing continues | One line, visible |
| Spool reaches its 512 MiB cap while E: is unavailable | Pause capture visibly and alert; retain all accepted events; record the paused interval after storage recovers | No accepted event is discarded; capture has a visible gap while storage is exhausted |
| Schema mismatch in MySQL | Sync pauses; agent keeps journaling; `doctor` alerts | None |
| Disk 0 hardware failure | Everything on C:, D: and E: is gone unless an off-disk backup exists | Total without backup |

### 3.5 Storage topology and the E: log volume

| Data | Location | Why |
| --- | --- | --- |
| Program files | `%LOCALAPPDATA%\Programs\PersonalUsageTracker` | Per-user install, no admin |
| Config, state, C: spool, temp | `%LOCALAPPDATA%\PersonalUsageTracker` | Per-user and private |
| **Usage event log (journal), operational logs, audit log, exports** | **`E:\PersonalUsageTracker`** | Your requirement |
| MySQL data directory | `D:\PUT\mysql` (recommended) or default | D: has 27 GB free; keeps E: and C: clear |
| Backups | Off-disk target you choose | E: shares Disk 0 with C: |

**Layout on E:**

```
E:\PersonalUsageTracker\
├─ .put-volume                 marker file: volume GUID, creation date
├─ journal\YYYY\MM\            put-<dev>-<date>-<n>.ndjson  (+ .seal, .gz when old)
├─ journal\quarantine\         repaired or rejected lines
├─ logs\agent\  logs\sync\     operational logs (JSON lines, size-capped)
├─ logs\audit\                 pause, purge, export, backup, config changes
├─ exports\                    CSV and JSON exports by month
└─ diagnostics\                small crash reports only
```

**Quota (2,048 MiB; caps are enforced, sizes are estimates to calibrate in the Phase 1 soak test):**

| Folder | Cap (MiB) | Basis |
| --- | --- | --- |
| `journal\` | 1,024 | About 6,500 events/day at about 350 B is roughly 2.3 MB/day raw, so about 15 months raw and years once gzipped |
| `logs\agent`, `logs\sync` | 384 | 10 MiB files, 30 days |
| `logs\audit` | 96 | Kept 365 days |
| `exports\` | 256 | Oldest pruned first |
| Reserve | 288 | About 14% free floor |

**Volume Guardian states** (checked every 30 s and on any write error; 2% hysteresis to avoid flapping):

| State | Condition | Behavior |
| --- | --- | --- |
| HEALTHY | GUID and marker match, writable, free ≥ 15% | Normal |
| LOW | Free 8–15% | Warn; gzip sealed segments older than 1 day; prune exports over quota |
| CRITICAL | Free 3–8% | Stop DEBUG logs; prune oldest exports and compressed logs; journal only |
| OFFLINE / FULL | Volume missing or locked, write error, or free < 3% | Write to C: spool; keep retrying |
| MISMATCH | Different GUID or no marker at the expected path | Refuse to write there; spool; alert |

**Recovery:** when HEALTHY returns, the spool is drained in order into E: segments. Each is fsynced and its SHA-256 verified before the spool copy is deleted.

**One-time volume setup** (`scripts/windows/Initialize-LogVolume.ps1`, elevated, `-WhatIf` first). It never partitions or formats:

1. Find the partition by label `Personal Usage Tracker log`; confirm NTFS and size ≈ 2 GB.
2. Confirm or assign letter `E:` (only if free).
3. Create the folder tree.
4. Set ACLs: current user Modify, SYSTEM and Administrators Full; remove the broad Users inheritance.
5. Write `.put-volume` with a new GUID and store it in the agent config.
6. Mark the tree not-content-indexed.
7. Print BitLocker status and suggest `manage-bde -autounlock -enable E:` (needs admin; the OS drive must be unlocked).

### 3.6 Process and threading model

One windowed executable, `put-agent.exe`, started by **Task Scheduler at user logon** (current user, not elevated, restart on failure 3 times at 1 min, ignore a second instance, plus a named-mutex guard). There is no Windows service because Session 0 cannot see user windows and V3 needed an unauthenticated socket to work around it.

Threads: probe and message loop · journal writer · sync worker · maintenance timers · control pipe. Every queue is bounded. An event is not accepted until journal append. Any pre-append queue overflow is reported; when journal and spool storage are both exhausted, capture visibly pauses and the gap is recorded after recovery. A `system.dropped` marker is used only when it can itself be durably journaled.

### 3.7 Windows-only V4.0 and the event contract

V4.0 is Windows-only. The event contract remains portable, while `PlatformProbe` is the OS boundary. Its P0 interface exposes `foreground_app()`, `idle_seconds()`, `session_locked()` and `power_state()`; the interface may be extended for P1 Windows notifications through an ADR. Browser profile discovery is owned by the browser readers, not the platform probe.

| Target | Release | Implementation notes |
| --- | --- | --- |
| Windows 10/11 | 4.0 | `ctypes` only (no pywin32). `SetWinEventHook` for foreground and name-change events, with 2 s polling fallback. `GetLastInputInfo` for idle (a timestamp, no input hooks). `WTSRegisterSessionNotification` for lock/unlock/logon/logoff. Power notifications for suspend/resume. `QueryFullProcessImageNameW` for the exe path. UWP apps appear as `ApplicationFrameHost.exe`, so resolve the real app from the child window. Elevated windows may deny process access, so label them “elevated” rather than “Unknown”. |

macOS/Linux collectors, services, and packaging are out of scope for this project. Ubuntu CI runs portable contract/unit checks only and does not imply Linux product support. Android collection and network ingest are also out of scope.

### 3.8 Technology choices

| Layer | Choice | Why | Alternative |
| --- | --- | --- | --- |
| Language | Python 3.13 (CI also on 3.14) | Fast to build; matches your V3 familiarity; a 1–5 s event loop needs no more | Go, if you want a single static binary |
| Packaging | `uv` with a hashed lockfile; PyInstaller `onedir`; Inno Setup per-user installer | Avoids “python on PATH”; onedir triggers fewer antivirus false positives than onefile | MSIX |
| DB | MySQL 9.7 LTS (8.4 LTS tested) | Your decision; newest LTS | — |
| DB access | SQLAlchemy 2.x Core, official `mysql-connector-python`, Alembic migrations | Versioned schema, parameterized queries only | PyMySQL |
| Validation | Pydantic v2 (`field_validator`) | Boundary validation | — |
| Secrets | `keyring` (Windows Credential Manager, per user) | The agent runs as the user, so the store matches | — |
| CLI / tray | Typer; pystray + Pillow | Small and maintained | — |
| Logging | stdlib logging, JSON formatter, quota-aware rotating handler | Quota control on E: | structlog |
| Quality | ruff, mypy `--strict`, bandit, pip-audit, gitleaks, pytest, Hypothesis, mutmut (nightly) | Evidence-based gates | — |
| CI | GitHub Actions: `windows-latest` and `ubuntu-latest`; disposable MySQL 9.7/8.4 services for DB compatibility jobs | Windows product checks and portable contract/unit tests; Ubuntu is not a product target | — |

**MySQL on a personal machine has a cost:** idle memory is typically a few hundred MB and it needs upgrades. Because the journal is the source of truth, MySQL can be stopped without data loss. Recommended settings keep it small (section 4.5).

### 3.9 Repository layout (new repo, e.g. `personal-usage-tracker-v4`)

```
personal-usage-tracker-v4/
├─ AGENTS.md                 rules for AI agents (section 6)
├─ pyproject.toml  uv.lock
├─ docs/                     PRD.md TRD.md adr/ security/ evidence/
├─ schemas/                  event.v1.json
├─ src/put/
│  ├─ core/      events.py ids.py clock.py journal.py spool.py guardian.py quota.py
│  ├─ platform/  base.py fake.py windows/
│  ├─ privacy/   policy.py redact.py urls.py
│  ├─ browsers/  chromium.py firefox.py cursor.py
│  ├─ sync/      worker.py intervals.py rollups.py retention.py
│  ├─ db/        engine.py models.py repo.py
│  ├─ cli/       main.py doctor.py reports.py export.py backup.py
│  ├─ ui/        tray.py
│  └─ agent.py   composition root
├─ migrations/  sql/  installer/  scripts/windows/
├─ tests/        unit/ contract/ integration/ chaos/ fixtures/
└─ .github/workflows/
```

## 4. Technical Requirements Document (TRD)

### 4.1 Event envelope v1

One JSON object per journal line, validated against `schemas/event.v1.json`.

```json
{"v":1,"id":"01963f5a-7c2e-7b1a-9d4e-3a5c8b21f0aa","dev":"6f1c2d3e-...","seq":48211,
 "boot":"b2c1...","ts":"2026-12-06T09:14:03.512Z","mono_ns":8123456789000,"tzo":330,
 "type":"app.focus","rv":3,
 "data":{"app":"Code.exe","app_path_hash":"9a3f...","title":"agent.py - put","title_mode":"redacted","pid":11824}}
```

| Field | Meaning |
| --- | --- |
| `v` | Envelope version. Additive changes only within v1; breaking changes mean v2 plus a migrator |
| `id` | UUIDv7 (`uuid.uuid7()` on Python 3.14, small shim on 3.13) |
| `dev` | Device UUID created at install |
| `seq` | Per-device monotonic integer; recovered from the last journal line on start; never reused |
| `boot` | Boot session ID |
| `ts`, `mono_ns`, `tzo` | UTC wall time (ms, `Z`), monotonic nanoseconds, local UTC offset in minutes at capture |
| `rv` | Redaction ruleset version applied |

| Type | Data | Notes |
| --- | --- | --- |
| `app.focus` | app, app\_path\_hash, title, title\_mode, pid | Emitted on focus or title change (debounced 1 s) and as a snapshot after any resume |
| `activity.idle_start` / `idle_end` | idle\_threshold\_s | `ts` of idle\_start is **back-dated to the last input time**; default threshold 120 s |
| `session.lock` / `unlock` / `logon` / `logoff` | none | From WTS notifications |
| `power.suspend` / `resume` | none |  |
| `agent.start` / `stop` / `heartbeat` | version, reason | Heartbeat every 60 s |
| `web.visit` | browser, profile\_hash, source\_row\_id, url, title, visit\_ts, duration\_s | URL already normalized and redacted |
| `privacy.pause` / `resume` | reason |  |
| `system.dropped` / `clock_adjust` | count, reason / delta\_ms | The only loss and clock-jump markers |

### 4.2 Journal specification

- **Segments:** `put-<devshort>-<YYYYMMDD>-<NNN>.ndjson`; rotate at 16 MiB or UTC midnight.
- **Line format:** `<crc32c hex8><TAB><json><LF>`.
- **Durability:** group-commit fsync on a 1 s timer, every 64 events, and immediately on lock, suspend and stop.
- **Sealing:** on rotate, write `.seal` JSON with segment name, line count, first and last `seq`, SHA-256, and the previous seal’s SHA-256. This is a tamper-evident chain, not tamper-proof.
- **Compression:** gzip (stdlib) for sealed segments older than 1 day.
- **Reading:** the sync worker reads only complete lines; the active segment is read up to its last full line.
- **Start-up repair:** scan the last segment, truncate at the first bad CRC or partial line, and copy the removed bytes to `quarantine/`.
- **Spool:** identical format under `%LOCALAPPDATA%\PersonalUsageTracker\spool`; capped at 512 MiB.
- **Sanctioned mutation:** `put purge` rewrites affected sealed segments into a new generation, re-seals them and logs an audit entry. This is the only time a sealed segment changes.

### 4.3 Sync algorithm (effectively-once)

1. Load `sync_state` for the device: segment, offset, last\_seq, builder\_state.
2. Read up to 500 lines or 2 s.
3. Validate each line against the schema. Invalid lines go to `quarantine_events` and the quarantine folder and never block the cursor.
4. In **one transaction:** insert into `events_raw` with `ON DUPLICATE KEY UPDATE event_id = event_id`; run the interval builder over the batch; upsert `usage_intervals` and `web_visits`; update affected rollup days; upsert `sync_state`; commit.
5. Transient errors (lost connection, deadlock 1213, lock-wait timeout 1205): roll back and retry with decorrelated jitter (base 1 s, cap 300 s). Permanent errors (permission, schema): pause sync and raise a `doctor` alert.
6. Circuit breaker: open for 60 s after 5 consecutive failures.
7. `put rebuild --from DATE` clears the derived tables for a range and replays the journal.

### 4.4 Interval builder rules

| Rule | Behavior |
| --- | --- |
| Open | After `app.focus`. The agent always emits an `app.focus` snapshot after idle\_end, unlock, resume and start, so the builder never guesses the current app |
| Close | Next `app.focus` (focus\_change) · `idle_start` (at its back-dated ts) · `session.lock` · `power.suspend` · `agent.stop` · **heartbeat gap**: no event of any kind for more than 150 s closes at the last seen time |
| Clock safety | Within one `boot`, duration comes from `mono_ns` deltas; if wall and monotonic differ by more than 5 s, record `clock_adjust` and prefer monotonic |
| Limits | An interval longer than 12 h is split and flagged. Intervals under 1 s stay in `events_raw` but are not materialized |
| Purity | `builder(state, event) -> (state, outputs)` with no I/O |

Property tests (Hypothesis) must hold for any event stream: no overlapping intervals per device; the sum of durations never exceeds the wall span; replay is idempotent; **results are identical for any batch split**.

### 4.5 MySQL design

Engine InnoDB, charset `utf8mb4`, all times `DATETIME(6)` in UTC (never `TIMESTAMP`). Each connection runs `SET time_zone='+00:00'` on init. Primary keys on UUIDs use `BINARY(16)`. No partitioning in V4.0: at a few thousand rows a day, indexes are enough.

```sql
CREATE DATABASE put4 CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE put4;

CREATE TABLE devices (
  device_id BINARY(16) PRIMARY KEY, name VARCHAR(128) NOT NULL,
  platform VARCHAR(16) NOT NULL, os_version VARCHAR(64),
  iana_tz VARCHAR(64) NOT NULL, agent_version VARCHAR(32) NOT NULL,
  first_seen_utc DATETIME(6) NOT NULL, last_seen_utc DATETIME(6) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE categories (
  category_id SMALLINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(64) NOT NULL UNIQUE,
  productivity_score TINYINT NOT NULL DEFAULT 0,
  CONSTRAINT ck_score CHECK (productivity_score BETWEEN -2 AND 2)
) ENGINE=InnoDB;

CREATE TABLE apps (
  app_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  exe_name VARCHAR(255) NOT NULL, exe_path_hash BINARY(32) NOT NULL,
  display_name VARCHAR(255), category_id SMALLINT UNSIGNED,
  UNIQUE KEY uq_app (exe_name, exe_path_hash),
  FOREIGN KEY (category_id) REFERENCES categories(category_id)
) ENGINE=InnoDB;

CREATE TABLE domains (
  domain_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  registrable_domain VARCHAR(255) NOT NULL UNIQUE, category_id SMALLINT UNSIGNED,
  FOREIGN KEY (category_id) REFERENCES categories(category_id)
) ENGINE=InnoDB;

CREATE TABLE events_raw (
  event_id BINARY(16) PRIMARY KEY, device_id BINARY(16) NOT NULL,
  seq BIGINT UNSIGNED NOT NULL, boot_id BINARY(16),
  ts_utc DATETIME(6) NOT NULL, tz_offset_min SMALLINT NOT NULL,
  type VARCHAR(32) NOT NULL, schema_version SMALLINT NOT NULL,
  payload JSON NOT NULL, journal_segment VARCHAR(64) NOT NULL,
  ingested_utc DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  UNIQUE KEY uq_device_seq (device_id, seq),
  KEY ix_device_ts (device_id, ts_utc), KEY ix_type_ts (type, ts_utc),
  FOREIGN KEY (device_id) REFERENCES devices(device_id)
) ENGINE=InnoDB;

CREATE TABLE usage_intervals (
  interval_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  source_event_id BINARY(16) NOT NULL, device_id BINARY(16) NOT NULL,
  app_id INT UNSIGNED NOT NULL, start_utc DATETIME(6) NOT NULL,
  end_utc DATETIME(6) NOT NULL, duration_s INT UNSIGNED NOT NULL,
  title_redacted VARCHAR(512),
  close_reason ENUM('focus_change','idle','lock','suspend','heartbeat_gap','shutdown') NOT NULL,
  UNIQUE KEY uq_src (source_event_id),
  KEY ix_dev_start (device_id, start_utc), KEY ix_app_start (app_id, start_utc),
  CONSTRAINT ck_span CHECK (end_utc >= start_utc),
  FOREIGN KEY (app_id) REFERENCES apps(app_id)
) ENGINE=InnoDB;

CREATE TABLE web_visits (
  visit_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  source_event_id BINARY(16) NOT NULL UNIQUE, device_id BINARY(16) NOT NULL,
  browser ENUM('chrome','edge','brave','firefox','safari','other') NOT NULL,
  profile_hash BINARY(8) NOT NULL, domain_id INT UNSIGNED NOT NULL,
  url_redacted VARCHAR(1024) NOT NULL, title_redacted VARCHAR(512),
  visit_utc DATETIME(6) NOT NULL, duration_s INT UNSIGNED NOT NULL DEFAULT 0,
  KEY ix_dev_visit (device_id, visit_utc), KEY ix_domain_visit (domain_id, visit_utc),
  FOREIGN KEY (domain_id) REFERENCES domains(domain_id)
) ENGINE=InnoDB;

CREATE TABLE daily_rollups (
  day_local DATE NOT NULL, device_id BINARY(16) NOT NULL,
  dim ENUM('app','domain','category') NOT NULL, dim_id INT UNSIGNED NOT NULL,
  active_s INT UNSIGNED NOT NULL, sessions INT UNSIGNED NOT NULL,
  PRIMARY KEY (day_local, device_id, dim, dim_id)
) ENGINE=InnoDB;

CREATE TABLE sync_state (
  device_id BINARY(16) PRIMARY KEY, journal_segment VARCHAR(64) NOT NULL,
  byte_offset BIGINT UNSIGNED NOT NULL, last_seq BIGINT UNSIGNED NOT NULL,
  builder_state JSON, updated_utc DATETIME(6) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE quarantine_events (
  quarantine_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, device_id BINARY(16),
  journal_segment VARCHAR(64), byte_offset BIGINT UNSIGNED,
  reason VARCHAR(255) NOT NULL, raw_line MEDIUMTEXT,
  quarantined_utc DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
) ENGINE=InnoDB;

CREATE TABLE audit_log (
  audit_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, ts_utc DATETIME(6) NOT NULL,
  actor VARCHAR(64) NOT NULL, action VARCHAR(64) NOT NULL, detail JSON
) ENGINE=InnoDB;
```

**Accounts (least privilege):** `put_app` (DML on `put4.*` only), `put_ro` (SELECT), and `put_migrate` (DDL, used only by `put migrate`, password prompted). The `put_app` password lives in Credential Manager.

**Server settings for a personal machine:** `bind-address=127.0.0.1`, `local_infile=OFF`, `skip_name_resolve=ON`, `max_connections=20`, `innodb_buffer_pool_size=128M`, `performance_schema=OFF`, and keep binary logs small (`binlog_expire_logs_seconds=259200`) or off, because backups use dump plus journal.

### 4.6 Browser ingestion

- **Chromium family** (Chrome, Edge, Brave): intended reader uses `History` and sidecar files with an ID cursor. The blueprint's proposed disk copy into a private temp folder may contain unredacted history and conflicts with the privacy goal. Do not implement it or read a real profile until H3 and until a memory-backed snapshot is validated or the owner approves a clearly scoped exception. Query shape after that decision: `visits JOIN urls WHERE visits.id > :cursor ORDER BY visits.id LIMIT 1000`.
- **Units:** `visit_time` is microseconds since 1601-01-01 UTC; `visit_duration` is **microseconds**, converted to whole seconds at capture (this is the V3 F04 and F05 fix). Skip non-http(s) schemes.
- **Cursor:** last `visits.id` per (browser, profile), stored atomically and recorded in each event as `source_row_id`. If `MAX(id)` is below the cursor (history cleared or rebuilt), log it and resume from the last known visit time with dedupe on `source_row_id`.
- **Firefox:** `places.sqlite`, `moz_historyvisits.visit_date` (microseconds since Unix epoch, UTC) joined to `moz_places`. Firefox records no duration, so `duration_s` is 0.
- **Honest limit:** history duration is not the same as time spent focused on a tab. V4.0 reports visits and per-site history duration, plus overall browser focus time from app intervals. Exact per-site active time needs a browser extension (candidate for V4.2).

### 4.7 Privacy and redaction

All steps run in the agent **before the journal write**, so raw sensitive text never reaches E: or MySQL.

1. **Capture policy** per app and per domain: `full`, `redacted` (default), `hash`, or `none`. Defaults to `none` for password managers. Private or incognito windows (title markers) store no title or URL.
2. **URL normalizer:** lowercase scheme and host; strip user info and fragment; drop the query string by default (`strip`, `allowlist` or `keep`); keep the first 2 path segments; derive the registrable domain from an offline public-suffix snapshot.
3. **Title and URL scrubber** (versioned `rv`): emails, 13–19 digit runs that pass a Luhn check, JWTs, long hex or base64url tokens (32+ chars), `Bearer` tokens, cloud key patterns, and `key=value` secrets. Each match becomes `[REDACTED:kind]`.
4. **Truncate:** titles to 256 characters and URLs to 1,024.
5. **Corpus test:** at least 200 labeled strings, zero known leaks, and a measured false-positive rate in the evidence bundle.

### 4.8 Threat model

| Threat | Mitigation | Residual risk |
| --- | --- | --- |
| Other local users read logs | NTFS ACLs on E: and `%LOCALAPPDATA%`; BitLocker at rest | Same-user malware can read what the user can read |
| Local process injects fake events | No listener; control pipe restricted to the current user | Same-user malware |
| Log tampering | Sealed segments with a hash chain; audit of any rewrite | Detects, does not prevent |
| DB credential theft | Credential Manager; least-privilege `put_app`; loopback bind | Same-user malware |
| Injection from titles or URLs | Parameterized queries only; JSON payloads; CSV cells starting with `=`, `+`, `-`, `@`, tab or CR are neutralized | Low |
| Disk exhaustion | Per-folder quotas and Guardian states; pause capture visibly if E: and the C: spool are both full; report the paused interval after recovery | No accepted event is discarded; no capture is promised while all storage is exhausted |
| Supply chain | Hashed lockfile, `pip-audit`, SBOM, GitHub Actions pinned by commit SHA, Dependabot | Residual upstream risk |
| Antivirus false positives | No input hooks; onedir build; sign binaries if possible; publish checksums | Possible on unsigned builds |

### 4.9 Configuration (`%LOCALAPPDATA%\PersonalUsageTracker\config.toml`)

```toml
[storage]
log_volume_label = "Personal Usage Tracker log"
log_volume_guid  = ""            # written by Initialize-LogVolume.ps1
preferred_drive  = "E"
root_dir         = "PersonalUsageTracker"
spool_max_mib    = 512

[capture]
idle_threshold_s = 120
heartbeat_s      = 60
title_mode       = "redacted"    # full | redacted | hash | none
url_query_mode   = "strip"       # strip | allowlist | keep

[database]
host = "127.0.0.1"
port = 3306
name = "put4"
user = "put_app"                 # password read from Credential Manager

[retention]
raw_days = 400
interval_days = 1825
```

### 4.10 CLI surface

`put status` · `put doctor` · `put pause | resume` · `put report today|week|month --by app|site|category` · `put export --from --to --format csv|json` · `put purge --app/--domain/--from/--to` · `put rebuild --from` · `put backup --to` · `put restore --from` · `put migrate` · `put config`

### 4.11 Observability

Structured JSON logs with `ts`, `level`, `component`, `event`, `device`, `trace`. Audit events go to `logs\audit` and `audit_log` for pause, resume, purge, export, backup, restore, config change and any journal rewrite. `status.json` exposes counters (events captured, journaled, journal lag, spool bytes, sync lag, dropped events, Guardian state), and `put doctor` reads it.

### 4.12 Test strategy and gates

| Layer | Scope | Tooling |
| --- | --- | --- |
| Unit | Event factory, redaction, URL normalizer, builder (Hypothesis), CSV sanitizer | pytest, Hypothesis |
| Contract | Every emitted event validates against `event.v1.json` | jsonschema |
| Integration | Real MySQL 9.7 and 8.4 containers; migrate up and down; replay the same journal 3 times and compare tables | Testcontainers or CI services |
| Platform | Windows probes on `windows-latest`; fake probe everywhere else; browser parsing against **real** Chrome, Edge and Firefox history fixtures | pytest |
| Chaos | kill -9 mid-write, truncate or bit-flip the tail, ENOSPC, E: removed (fake volume; real VHD nightly), MySQL killed, clock jump, duplicate replay, second agent start | pytest, scripts |
| Soak | 24 h run measuring CPU, RSS, journal growth, sync lag | Scheduled job |
| Security | Static analysis, dependency audit, secret scan | bandit, pip-audit, gitleaks |

**PR gates:** ruff clean, mypy `--strict` clean, all tests green with no collection errors, coverage on `core/`, `privacy/` and `sync/` of at least 90% with no decrease, migration up and down passes, security scans clean. A merge requires CI evidence, not an agent’s statement.

**Per-phase evidence bundle:** JUnit XML, coverage report, chaos report, soak graph, `put doctor` output, SBOM and the CI run link, all stored under `docs/evidence/<phase>/`.
