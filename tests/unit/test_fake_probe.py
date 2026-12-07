"""Behavior checks for the deterministic, OS-independent platform fake."""

from __future__ import annotations

import math
from dataclasses import FrozenInstanceError

import pytest

from put.platform.base import ForegroundApp, PlatformProbe, PowerState
from put.platform.fake import FakeProbe, create_fake_probe


def test_default_fake_has_known_initial_state() -> None:
    probe: PlatformProbe = create_fake_probe()

    assert probe.foreground_app() is None
    assert probe.idle_seconds() == 0.0
    assert probe.session_locked() is False
    assert probe.power_state() is PowerState.AWAKE


def test_fake_probe_mutators_update_reported_state() -> None:
    probe = FakeProbe()
    foreground = ForegroundApp(
        app="editor.exe",
        app_path_hash="a" * 64,
        title="sample.py — synthetic fixture",
        pid=1234,
    )

    probe.set_foreground(foreground)
    probe.set_idle_for_seconds(42.5)
    probe.set_locked(True)
    probe.set_power_state(PowerState.SUSPENDING)

    assert probe.foreground_app() == foreground
    assert probe.idle_seconds() == 42.5
    assert probe.session_locked() is True
    assert probe.power_state() is PowerState.SUSPENDING


def test_fake_probe_can_represent_unknown_session_state_and_missing_foreground() -> None:
    probe = FakeProbe(locked=None)
    probe.set_foreground(
        ForegroundApp(
            app="editor.exe",
            app_path_hash=None,
            title="synthetic title",
            pid=12,
        )
    )
    probe.set_foreground(None)
    probe.set_locked(None)
    probe.set_power_state(PowerState.UNKNOWN)

    assert probe.foreground_app() is None
    assert probe.session_locked() is None
    assert probe.power_state() is PowerState.UNKNOWN


def test_create_fake_probe_returns_independent_instances() -> None:
    first = create_fake_probe()
    second = create_fake_probe()

    first.set_idle_for_seconds(15)

    assert first.idle_seconds() == 15
    assert second.idle_seconds() == 0


def test_foreground_app_is_immutable() -> None:
    foreground = ForegroundApp(
        app="editor.exe",
        app_path_hash=None,
        title="synthetic title",
        pid=12,
    )

    with pytest.raises(FrozenInstanceError):
        foreground.title = "changed"  # type: ignore[misc]


@pytest.mark.parametrize("idle_seconds", [-0.1, math.nan, math.inf, -math.inf])
def test_constructor_rejects_invalid_idle_duration(idle_seconds: float) -> None:
    with pytest.raises(ValueError, match="finite, nonnegative"):
        FakeProbe(idle_for_seconds=idle_seconds)


@pytest.mark.parametrize("idle_seconds", [-0.1, math.nan, math.inf, -math.inf])
def test_setter_rejects_invalid_idle_duration(idle_seconds: float) -> None:
    probe = FakeProbe()

    with pytest.raises(ValueError, match="finite, nonnegative"):
        probe.set_idle_for_seconds(idle_seconds)

    assert probe.idle_seconds() == 0
