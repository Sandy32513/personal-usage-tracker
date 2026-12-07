# ADR-001: Python and project tooling

- **Status:** Accepted for V4.0 foundation
- **Context:** V4 is a Windows-first local agent with a platform-neutral event contract. The provided blueprint selects Python 3.13, with CI also checking 3.14.
- **Decision:** Implement in Python 3.13+, support Python 3.14 in CI, manage project dependencies with `uv`, and require ruff, mypy strict, and pytest checks.
- **Consequences:** Runtime APIs must work on Python 3.13. Features added in 3.14 need a compatibility implementation or a raised minimum version recorded in a new ADR.
- **Evidence:** This is a project decision; passing CI evidence is pending.
