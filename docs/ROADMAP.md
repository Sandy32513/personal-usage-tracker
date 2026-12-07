## 5. Development Roadmap

Durations are **my estimates** for one owner working with AI agents. Recalibrate after Phase 1. Every exit criterion needs **evidence** (CI run, artifact or command output), not an agent’s statement.

### 5.1 Phases

| Phase | Est. | Scope | Exit criteria |
| --- | --- | --- | --- |
| **P0 Foundation** | 3–4 days | New local repo; `uv`, ruff, mypy, pytest; CI on Windows plus portable Ubuntu contract/unit checks, with disposable MySQL 9.7/8.4 services; ADRs 001–006; `event.v1.json`; threat model; `AGENTS.md`; `PlatformProbe` plus fake | CI green on the skeleton, including a compile and import smoke test; ADRs merged; contract tests run |
| **P1 Capture + journal on E:** | 10–12 days | Windows probes (foreground, idle, session, power, UWP); event factory; journal write, read, seal, repair; spool; Volume Guardian; quota manager; `Initialize-LogVolume.ps1`; `put doctor` v0 | 1,000 kill-9 cycles with 0 lost and 0 duplicated events; tail repair works; fake E: removal and return drains the spool; real-VHD nightly passes; 24 h soak at CPU ≤ 1% and RSS ≤ 80 MB; manual run on your real E: (gate H2) |
| **P2 MySQL + sync + intervals** | 8–10 days | Alembic migrations; DDL; accounts; credentials; sync worker (checkpoint in transaction, retry, breaker); interval builder; rollups; `put rebuild`; `put migrate` | Hypothesis properties pass; 3 replays give identical tables (hash compare); MySQL 9.7 and 8.4 both green; migrate up and down; kill MySQL mid-batch with no loss or duplicates; accuracy within ±2% in 3 scripted scenarios |
| **P3 Browsers + privacy** | 8–10 days | Chromium and Firefox readers against synthetic fixtures matching real formats; cursor; privacy pipeline and policy; corpus; `put purge` | Synthetic fixtures parse correctly (UTC, microseconds to seconds); tests run under UTC, UTC+05:30 and UTC-08:00; redaction corpus has 0 leaks; purge clears DB and journal with an audit entry |
| **P4 CLI, reports, tray, ops** | 8–10 days | Reports and exports; CSV sanitizer; tray; pause and resume; full `doctor`; retention; backup and restore | Backup, wipe, restore, rebuild gives a database equal to the original; `doctor` flags every injected fault (volume offline, mismatch, low space, DB down, sync lag); exports with injection payloads stay inert in Excel and LibreOffice |
| **P5 Installer + release** | 5–7 days | Per-user Inno Setup installer; Task Scheduler registration; uninstall keeps data; upgrade path; checksums (and signing if available); user guide | Clean Windows VM: install, capture, reboot, resume, uninstall all pass; upgrade keeps data; **V4.0 GA gate:** all NFRs measured in the evidence bundle |
| **P6 Out of scope** | — | macOS/Linux collectors, services, and packaging are excluded from this Windows-only project | No implementation or phase exit |
| **P7 Optional** | Open | Loopback dashboard; V3 importer; browser extension for exact per-site time; Android collector spec | Decided after real V4.0 use |

Estimated total: **about 6–8 weeks to V4.0 GA**; recalibrate after P1. No V4.1 estimate applies to this project.

### 5.2 Human gates (you approve, agents stop)

| Gate | Before… |
| --- | --- |
| H1 | Creating the repo and Antigravity workspace |
| H2 | Any script touching E: (review the `-WhatIf` output first) |
| H3 | Reading real browser history on your machine |
| H4 | Installing or configuring MySQL (service, data directory, credentials) |
| H5 | First install with Task Scheduler |
| H6 | Each phase exit |

### 5.3 Risk register

| # | Risk | Likelihood / impact | Mitigation |
| --- | --- | --- | --- |
| R1 | Non-Windows product support is accidentally added to this Windows-only project | Low / Medium | Scope gate in PRD/AGENTS; P6 is explicitly out of scope |
| R2 | Win32 hooks and session notifications are fiddly | Medium / High | Early spike in P1; polling fallback; Windows CI |
| R3 | Browser history locks or format drift | Medium / Medium | Synthetic fixtures matching real formats; resolve snapshot handling at H3; versioned parsers; `doctor` warning |
| R4 | MySQL footprint and upkeep on a laptop | Medium / Low | Tuned settings; the journal lets MySQL be off |
| R5 | E: shares Disk 0; BitLocker leaves E: locked at boot | High / High | Off-disk backup requirement; spool; auto-unlock hint; MISMATCH state |
| R6 | Antivirus flags the binary | Medium / Medium | No input hooks; onedir; sign; publish checksums |
| R7 | **AI agents drift, invent APIs, or report unverified “green”** | High / High | `AGENTS.md` rules; evidence-gated merges; reviewer veto; human gates; small PRs |
| R8 | Scope creep (dashboard, mobile) | Medium / Medium | Non-goals; V4.2 backlog |
| R9 | Sensitive text leaks into logs | Medium / High | Apply the same scrubber to logs; log-scan test in CI |
