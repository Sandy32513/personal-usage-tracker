# ADR-004: Local loopback MySQL

- **Status:** Accepted for V4.0 foundation
- **Context:** The owner confirmed a single Windows device. The blueprint requires MySQL 9.7 LTS and tests against MySQL 8.4 LTS.
- **Decision:** V4.0 uses local MySQL bound to loopback. Do not support remote multi-device writes or add replication/failover machinery. Target MySQL 9.7 LTS and test compatibility with 8.4 LTS. CI may use disposable MySQL services; installation/configuration on the owner's machine remains behind H4.
- **Consequences:** The journal remains authoritative if MySQL is unavailable. A later multi-device request requires a separate authenticated transport and security ADR.
- **Evidence:** Single-device scope confirmed by the owner on 2026-12-06. See the [MySQL 9.7 Reference Manual](https://dev.mysql.com/doc/refman/9.7/en/) and [release model](https://dev.mysql.com/doc/refman/9.7/en/mysql-releases.html). The CI workflow is defined in [ci.yml](../../.github/workflows/ci.yml); no GitHub CI run is available yet. No owner machine database was touched.
