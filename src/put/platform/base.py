"""Platform-neutral contracts for sampling local user activity."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class PowerState(StrEnum):
    """Coarse power state exposed by a platform probe."""

    AWAKE = "awake"
    SUSPENDING = "suspending"
    SUSPENDED = "suspended"
    RESUMING = "resuming"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class ForegroundApp:
    """In-memory foreground snapshot awaiting privacy processing; never persist directly."""

    app: str
    app_path_hash: str | None
    title: str
    pid: int


class PlatformProbe(Protocol):
    """Read-only OS probe boundary; implementations must not hook input."""

    def foreground_app(self) -> ForegroundApp | None:
        """Return the current foreground app or ``None`` if unavailable."""

    def idle_seconds(self) -> float:
        """Return seconds since last input, without recording input events."""

    def session_locked(self) -> bool | None:
        """Return lock state, or ``None`` when the platform cannot tell."""

    def power_state(self) -> PowerState:
        """Return the latest coarse system power state."""
