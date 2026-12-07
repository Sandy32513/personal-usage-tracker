# ADR-003: Use a visible per-user Windows agent

- **Status:** Accepted for V4.0 foundation
- **Context:** The tracker monitors the owner's interactive session and should not run as a hidden or elevated service.
- **Decision:** Use one visible per-user agent process at normal user privilege. Do not add a Windows service, network listener, or ingest IPC. Task Scheduler registration is a later installer detail and remains behind H5.
- **Consequences:** Capture follows the signed-in owner's session. The tray remains the visible control surface. Installation and reboot behavior must be verified before release.
- **Evidence:** Design decision from the supplied blueprint; installation is not implemented or approved in P0.
