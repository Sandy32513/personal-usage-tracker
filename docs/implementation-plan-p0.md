# P0 Foundation Implementation Plan

**Status:** Approved to execute by the owner's instruction, “READ THIS FILE EXECUTE,” on 2026-12-06. This records the concrete P0 work plan before implementation.

## Scope

Build the P0 Windows-only foundation for Personal Usage Tracker V4 in this fresh local repository. Do not reuse the V3 implementation or modify the V3 `main` branch. Do not inspect or write to E:, read real browser history, install or configure local MySQL, create Task Scheduler entries, or configure production services.

The local Codex workspace is used for implementation; no Antigravity workspace is available in this environment. The P0 source repository will be `outputs/personal-usage-tracker-v4/`.

The owner supplied `https://github.com/Sandy32513/personal-usage-tracker.git` as the hosting destination. It is the existing public V3 repository, so V4 will be published as a fresh code tree on a separate `v4-p0-foundation` branch based on the current V3 `main` commit. This shared Git base enables review and CI; it does not reuse V3 working-tree code. The existing V3 `main` branch will not be changed as part of P0.

## Confirmed product decisions

- V4.0 targets Windows 10/11 only; no macOS/Linux product collectors or packaging.
- One Windows device writes to local MySQL bound to loopback. Remote database access and a network listener are out of scope.
- Chrome, Edge, Brave, and Firefox are the intended V4.0 browser defaults. Categories are editable and ship without preassigned productivity scores.
- If E: and the C: spool both run out of space, capture visibly pauses and alerts; accepted journaled events are not discarded.
- An event is accepted after journal append. Group commit retains the specified maximum one-second power-loss window. When capture resumes after storage recovery, the paused interval is reported as a capture gap; do not claim continuous capture through exhaustion.

## Deferred gates

- Exact E: volume label/identity and off-disk backup destination remain owner inputs. P0 will keep volume identity configurable and will not query or write E:. They are required before real-volume initialization (H2) and backup acceptance.
- Browser snapshot handling must be resolved before reading real browser history (H3). P0 uses synthetic fixtures only; no real profile data enters the repository or CI.
- Local MySQL installation/configuration remains behind H4. CI may use disposable service containers only.
- Task Scheduler installation remains behind H5. P0 will not configure it.
- P0 phase exit remains behind H6; local results are evidence, not phase-completion approval.

## Workstreams and ownership

| Owner | Work | Paths |
|---|---|---|
| A0 Orchestrator | Repository rules, split source docs, ADRs, CI coordination, evidence index, integration | `AGENTS.md`, `README.md`, `docs/**`, `.agents/**`, `.github/workflows/ci.yml` |
| A2 Core-Journal | Versioned event contract and platform probe protocol/fake | `schemas/event.v1.json`, `examples/events/**`, `src/put/core/**`, `src/put/platform/base.py`, `src/put/platform/fake.py` |
| A8 QA-Chaos | Contract/unit checks and CI test gates | `tests/**` and the agreed CI test workflow section |
| A9 Security-Reviewer | Threat model and privacy/security review; source remains read-only | `docs/security/threat-model.md` |
| A0 integration | Resolve shared-file ownership before integrating contracts/tests/workflow | No feature-code ownership beyond the listed A0 paths |

## Planned files

- Project setup: `.gitignore`, `.python-version`, `pyproject.toml`, `uv.lock`, `AGENTS.md`, `README.md`.
- Source documentation split: `docs/AUDIT-V3.md`, `docs/PRD.md`, `docs/TRD.md`, `docs/ROADMAP.md`.
- Decisions: `docs/adr/ADR-001-language.md` through `ADR-006-uuidv7.md`.
- Security/evidence: `docs/security/threat-model.md`, `docs/evidence/phase-0/README.md`, and local validation output after checks run.
- Contract/runtime: `schemas/event.v1.json`, seventeen synthetic event samples (one for each event type), `src/put/platform/base.py`, `src/put/platform/fake.py`.
- Checks: `tests/contract/test_event_contract.py`, `tests/unit/test_fake_probe.py`, CI compile/import smoke, lint, strict types, tests, and security scans.
- Agent guidance: `.agents/rules/` plus role guidance for A0–A10. These are project instructions only; they do not grant later human gates.

## Validation and evidence

Run the P0 checks available locally: `ruff`, `mypy --strict`, `pytest` with collection errors treated as failures, contract tests, compile/import smoke, `bandit`, `pip-audit`, and `gitleaks`. The GitHub Actions workflow will target Windows and Ubuntu contract/unit jobs and disposable MySQL 9.7/8.4 services, with no owner data or local machine services. Save actual command output under `docs/evidence/phase-0/`.

The current host had Git but no usable Python or `uv` on PATH. A portable uv/Python toolchain was downloaded into the task's `work/` directory, outside the repository, and used for local checks; no machine-wide configuration was changed. GitHub Actions is green on the V4 branch; the existing V3 `main` branch remains untouched, so do not claim a green main-branch run or P0 exit. Stop before proceeding to P1 and report evidence and remaining gates.

## Risks and review notes

- The blueprint's “zero event loss” target must be described as zero loss of accepted durable events; a full E: plus full C: spool creates a visible capture gap by the confirmed owner choice.
- The browser temporary-copy privacy question remains unresolved; synthetic fixtures and schema work only in P0.
- The kickoff prompt asks for ten samples while the TRD defines seventeen event types. The contract review confirmed this mismatch; provide seventeen samples so every event type is directly represented.
- The agent event table assigns `version` and `reason` to start, stop, and heartbeat. P0 will require both fields for all three event types and state that interpretation in the contract documentation.
- CI Actions must be pinned to verified immutable SHAs. MySQL services and tests must remain isolated and disposable.

## Sequential Agency consultation record

- Backend Architect: keep single-device/local MySQL; retain device ID/sequence/boot ID; define event acceptance at durable journal append; pause visibly on storage exhaustion.
- Database Reliability Engineer: journal is source of truth; MySQL is rebuildable; sync writes and checkpoints must be transactional/idempotent in P2.
- Infrastructure Maintainer: CI stays isolated from E:, browser history, local MySQL, and Task Scheduler; use Windows and Ubuntu runners appropriately.
- AI-Generated Code Security Auditor: redact before persistence, use synthetic samples, keep local-only boundaries, pin CI dependencies/actions; resolve browser snapshot handling before H3.
- API Tester: the TRD defines seventeen event types, so provide seventeen fixtures despite the ten-sample kickoff wording; close envelope/payload objects; test malformed IDs/time and unknown types; treat this as a local contract rather than an HTTP API.
- Code Reviewer: review concrete P0 diff after implementation; no feature implementation delegated to reviewer.
