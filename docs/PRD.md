## 2. Product Requirements Document (PRD)

### 2.1 Problem and vision

People who want to understand where their computer time goes have two bad options: opaque cloud trackers, or fragile scripts. V4 is a **local-first, transparent, trustworthy** tracker: you own the data, you can see it, you can pause it, and the numbers reconcile with reality.

### 2.2 Users

- **Primary: the owner** (Sandy), tracking one Windows 10/11 computer for personal productivity insight.
- **Out of scope for this project:** additional devices and operating systems. The event contract keeps a device identifier for durable identity, but V4.0 only supports the owner's single Windows device.
- **Not a user: anyone being monitored by someone else.** See the guardrails in 2.3.

### 2.3 Goals, non-goals, guardrails

**Goals**

- G1. Time-in-app and time-on-site numbers that match a stopwatch within ±2%.
- G2. No loss of accepted journaled events across process kills and database outages. A sudden power loss may lose at most the one-second group-commit window. If both E: and the C: spool are full, capture pauses visibly and reports a gap after recovery; continuous capture during that condition is not promised.
- G3. Usage logs live on the dedicated E: volume, within its quota, with automatic fallback and recovery.
- G4. Privacy by default: sensitive text never reaches disk.
- G5. Rebuildable: MySQL can be wiped and rebuilt from the journal.

**Non-goals (V4.0):** keystroke, screenshot or clipboard capture; cloud sync; employer or parental monitoring; LLM analysis; a mobile collector (the contract is ready, the app is not); a web dashboard (optional later).

**Guardrails:** the agent is **visible** (tray icon always shown), **owner-controlled** (pause and purge any time) and **never hooks keyboard or mouse input**. It reads only the last-input timestamp, to detect idle. There is no stealth mode. This keeps it from being stalkerware-shaped and from tripping antivirus heuristics.

### 2.4 Functional requirements

| ID | Requirement | Priority | Release |
| --- | --- | --- | --- |
| FR-01 | Capture foreground app focus (app, redacted window title, process) | Must | 4.0 |
| FR-02 | Detect idle, lock/unlock, sleep/resume, logon/logoff, agent start/stop, and 60 s heartbeats | Must | 4.0 |
| FR-03 | Capture browser visits: Chrome, Edge, Brave (Chromium family) and Firefox, with correct UTC time and duration | Must | 4.0 |
| FR-04 | Durable append-only journal on the E: log volume, with C: spool fallback and automatic drain | Must | 4.0 |
| FR-05 | Idempotent sync to MySQL, with backlog replay and `put rebuild` from journal | Must | 4.0 |
| FR-06 | Derived usage intervals and daily rollups; editable categories with no preassigned productivity scores | Must | 4.0 |
| FR-07 | Reports (today, week, month; by app, site, category; timeline) in CLI, plus CSV and JSON export | Must | 4.0 |
| FR-08 | Privacy controls: pause and resume, per-app and per-site capture policy, redaction rules, purge by range, app or domain (audited) | Must | 4.0 |
| FR-09 | Retention and compaction: raw 400 days by default; rollups kept indefinitely; all configurable | Must | 4.0 |
| FR-10 | `put doctor`: checks volume, quota, BitLocker state (where readable), journal integrity, DB, sync lag, clock skew | Must | 4.0 |
| FR-11 | Per-user installer and uninstaller (no admin, except the optional one-time volume init); data kept on uninstall | Must | 4.0 |
| FR-12 | `put backup` and `put restore` (mysqldump plus sealed journal copy to a user-chosen off-disk target) | Must | 4.0 |
| FR-13 | Multi-device registry; all devices write to one database | Out of scope | Not scheduled |
| FR-14 | macOS and Linux collectors | Out of scope | Not scheduled |
| FR-15 | Local web dashboard (loopback only) | Could | 4.2 |
| FR-16 | Optional importer for V3 CSV exports and V3 `events` table | Could | 4.2 |

### 2.5 Non-functional requirements

| Area | Requirement |
| --- | --- |
| Reliability | 1,000 randomized kill-9 cycles with zero lost or duplicated events; journal tail corruption is auto-repaired on start |
| Performance | Capture to journal p95 ≤ 50 ms; sync lag p95 ≤ 10 s when DB is healthy; agent CPU ≤ 1% average; RSS ≤ 80 MB; start to first journaled event ≤ 3 s |
| Storage | Fits the 2 GiB log volume with hard quotas; never fills it (free space floor 12%) |
| Security | No network listener; least-privilege DB account; secrets only in Credential Manager; tamper-evident sealed segments |
| Privacy | Redaction before persistence; defaults strip URL query strings and fragments |
| Compatibility | Windows 10 22H2+ and 11; Python 3.13 (CI also on 3.14); MySQL 9.7 LTS, tested on 8.4 LTS |
| Operability | One-command diagnostics; structured JSON logs; versioned migrations with a down path |

### 2.6 Success metrics

| Metric | Target | How measured |
| --- | --- | --- |
| Accuracy | Tracked time within ±2% of a stopwatch in 3 scripted scenarios (work, idle, lock/resume) | Acceptance test, recorded in the evidence bundle |
| Durability | 0 lost events in 1,000 chaos cycles; 0 duplicates after 3 full replays | Chaos suite in CI (nightly) |
| Footprint | CPU ≤ 1%, RSS ≤ 80 MB over a 24 h soak | Soak job |
| Quality gate | 100% of merged PRs pass lint, types, tests, security scans | CI |

### 2.7 Release scope

- **V4.0 (Windows):** FR-01 to FR-12 for one device, plus the relevant local device registry behavior in FR-13 only as needed by the schema.
- **V4.1:** not part of this project. macOS/Linux support is not scheduled.
- **V4.2:** optional dashboard and V3 importer (FR-15, FR-16).

### 2.8 Open questions

1. Exact E: volume label/identity and off-disk backup destination remain owner inputs before volume initialization and backup acceptance.
2. Browser snapshot handling must be resolved before H3; synthetic fixtures are used until then.
