"""Deterministic, OS-independent PlatformProbe used by tests and examples."""

from __future__ import annotations

import math

from put.platform.base import ForegroundApp, PlatformProbe, PowerState


class FakeProbe:
    """Mutable fake probe with explicit state updates and deterministic reads."""

    def __init__(
        self,
        *,
        foreground: ForegroundApp | None = None,
        idle_for_seconds: float = 0.0,
        locked: bool | None = False,
        power: PowerState = PowerState.AWAKE,
    ) -> None:
        self._foreground = foreground
        self._idle_for_seconds = self._validate_idle(idle_for_seconds)
        self._locked = locked
        self._power = power

    def foreground_app(self) -> ForegroundApp | None:
        return self._foreground

    def idle_seconds(self) -> float:
        return self._idle_for_seconds

    def session_locked(self) -> bool | None:
        return self._locked

    def power_state(self) -> PowerState:
        return self._power

    def set_foreground(self, app: ForegroundApp | None) -> None:
        self._foreground = app

    def set_idle_for_seconds(self, seconds: float) -> None:
        self._idle_for_seconds = self._validate_idle(seconds)

    def set_locked(self, locked: bool | None) -> None:
        self._locked = locked

    def set_power_state(self, state: PowerState) -> None:
        self._power = state

    @staticmethod
    def _validate_idle(seconds: float) -> float:
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError("idle duration must be a finite, nonnegative number")
        return seconds


def create_fake_probe() -> PlatformProbe:
    """Return a fresh default fake through the production-facing protocol."""

    return FakeProbe()
