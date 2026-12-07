# ADR-005: Redact before persistence

- **Status:** Accepted for V4.0 foundation; browser snapshot method remains open
- **Context:** Window titles and browser URLs can contain sensitive text. Redacting after journal or log writes is too late.
- **Decision:** Apply policy and redaction before any event, diagnostic, or quarantine data is persisted. Strip URL query strings and fragments by default. P0 fixtures are synthetic. Do not read real browser history until H3 and until a memory-backed snapshot method is validated or the owner approves a clearly scoped exception.
- **Consequences:** The event schema documents normalized/redacted values but cannot prove their privacy. P3 needs privacy corpus tests and review of every temporary, log, quarantine, and export path.
- **Evidence:** Owner confirmed the browser list on 2026-12-06; temporary snapshot handling is still unresolved. No real browser data has been accessed.
