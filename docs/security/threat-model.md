# P0 Threat Model

**Status:** P0 design review. Based on the supplied blueprint and current P0 contract, fake probe, tests, and workflow; it is not a security certification. Local tests, Bandit, pip-audit, Gitleaks directory scan, and one-commit Gitleaks Git scan have passed; the GitHub Actions run remains pending.

## Assets

- Window titles, process metadata, browser URLs/titles, activity timestamps, and derived usage reports.
- The append-only event journal, spool, MySQL database, exports, backups, and quarantine records.
- MySQL credentials and owner controls for pause, purge, and capture policy.

## Trust boundaries

- The visible agent runs in the owner's normal Windows user session.
- The journal and spool are local files. E: is a dedicated partition on the same physical disk and must be verified by volume identity before use.
- Local MySQL is bound to loopback for the confirmed single-device scope. No remote ingest listener is permitted.
- CI uses synthetic fixtures and disposable services; it has no access to the owner's browser profile, volumes, database, or credentials.

## P0 implementation review

The event schema closes the top-level envelope and event payloads against unknown properties, has a separate shape for each of the 17 event types, constrains `title_mode` to `redacted`, limits browser names to Chrome/Edge/Brave/Firefox, and checks UUID, UTC millisecond time, sequence, offset, and duration structure. This reduces malformed-event ambiguity. It **does not** prove that text was redacted or that event sequences are unique in production.

The platform contract returns a foreground title in an in-memory snapshot and explicitly says not to persist it directly. This is an intended boundary, not an enforced one yet: P0 has no production event factory, privacy implementation, journal writer, or redaction test. A future writer must accept only the privacy-processed event object, not serialize `ForegroundApp` directly.

The CI workflow pins its third-party actions to full commit SHAs, grants `contents: read`, disables Gitleaks comments and uploaded artifacts, and runs against synthetic repository data. Its MySQL job launches isolated 9.7/8.4 service containers with a run-scoped, non-secret test password; there is no wildcard root host and the owner's MySQL is not configured. Future integration jobs should use a limited `put_ci` account. The workflow has not yet been run, so these are configuration observations rather than validated controls.

## Threats and controls

| Threat | P0 control / later requirement |
|---|---|
| Sensitive title or URL text is written before redaction | Require redaction before journal, logs, quarantine, or export. Add synthetic secret-marker tests in privacy work. |
| Schema-valid URL still includes user-info, query parameters, or a fragment | The current `web.visit.url` schema checks URI shape only; it does not forbid credentials, query strings, fragments, or sensitive path segments. The producer must normalize and redact before serialization, with P3 tests for each case. |
| Raw foreground title bypasses the privacy stage | `ForegroundApp` is an in-memory probe result, not a persistable event. Keep the future pipeline ordered probe → policy/redaction → event factory → journal; test that raw marker strings do not appear in journal, logs, quarantine, or exports. |
| Event sequence is reused or IDs collide across restarts | Schema checks positive integers and UUIDv7 shape only. P1/P2 must persist the sequence safely and test monotonic recovery, uniqueness, and duplicate replay. |
| Temporary SQLite browser snapshot contains raw history | Unresolved. Use fixtures only; block real-history reads at H3 until a memory-backed method is validated or an explicit privacy exception is approved. |
| Local process injects arbitrary events | No TCP listener or unauthenticated ingest. Keep one process and later protect the CLI control pipe with current-user ACLs. |
| Other local user reads journals or secrets | Apply per-user filesystem ACLs; use per-user Credential Manager via `keyring` for DB secrets. Verify ACLs during installer phase. |
| Same-user malware reads data or credentials | Residual risk: the tracker cannot isolate itself from malware running as the same Windows account. Keep secrets out of logs and minimize stored raw text. |
| Database outage or corruption | Journal-first design; use idempotent sync and rebuild from journal. Prove backup/restore in P4. |
| E: is missing, wrong, locked, or full | Verify label and volume GUID; fail closed on mismatch; spool on C:; visibly pause and report a gap if both are full. Real E: initialization remains behind H2. |
| Supply-chain or dependency compromise | Lock dependencies with hashes; pin GitHub Actions to full commit SHAs; run dependency/security scans. |
| Hidden or elevated monitoring behavior | Visible tray, normal-user privilege, no keyboard/mouse hooks, screenshots, clipboard capture, or stealth mode. |

## Open items

- Confirm the E: volume label/identity and off-disk backup destination before H2/P4 acceptance.
- Decide the compliant temporary browser snapshot approach before H3.
- Verify filesystem ACLs, keyring behavior, local MySQL binding, and purge behavior in their implementation phases.
- Run the pinned-action workflow and full-history GitHub Gitleaks scan before any CI/security claim. Review action updates and dependency-lock changes as code.
- When database integration tests are added, create a limited CI-only `put_ci` account; do not grant the application account root privileges.

## P0 limits

No owner-machine test, browser-profile access, E: access, MySQL installation, or installer operation is claimed here. Local Bandit, pip-audit, and both Gitleaks results are recorded in `docs/evidence/phase-0/local-validation.md`; a GitHub Actions scan and remote CI run remain pending. Review and evidence are required as code is added. The event schema's privacy labels and this threat model are documentation controls only; enforcement must be demonstrated in later code and tests.
