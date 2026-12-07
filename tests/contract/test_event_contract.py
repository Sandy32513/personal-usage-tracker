"""Contract checks for the versioned journal event envelope."""

from __future__ import annotations

import copy
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "schemas" / "event.v1.json"
SAMPLES_DIR = REPO_ROOT / "examples" / "events"

EXPECTED_EVENT_TYPES = {
    "activity.idle_end",
    "activity.idle_start",
    "agent.heartbeat",
    "agent.start",
    "agent.stop",
    "app.focus",
    "clock_adjust",
    "power.resume",
    "power.suspend",
    "privacy.pause",
    "privacy.resume",
    "session.lock",
    "session.logoff",
    "session.logon",
    "session.unlock",
    "system.dropped",
    "web.visit",
}


def _read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as json_file:
        value: Any = json.load(json_file)
    assert isinstance(value, dict)
    return value


def _load_schema() -> dict[str, Any]:
    return _read_json(SCHEMA_PATH)


def _load_samples() -> list[dict[str, Any]]:
    return [_read_json(path) for path in sorted(SAMPLES_DIR.glob("*.json"))]


@pytest.fixture(scope="module")
def validator() -> Draft202012Validator:
    schema = _load_schema()
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=FormatChecker())


def test_schema_is_valid_draft_2020_12() -> None:
    Draft202012Validator.check_schema(_load_schema())


def test_all_synthetic_samples_validate(validator: Draft202012Validator) -> None:
    samples = _load_samples()
    assert len(samples) == len(EXPECTED_EVENT_TYPES)
    for sample in samples:
        validator.validate(sample)


def test_sample_corpus_covers_every_event_type() -> None:
    samples = _load_samples()
    assert {sample["type"] for sample in samples} == EXPECTED_EVENT_TYPES


def test_sample_event_ids_are_unique() -> None:
    event_ids = [sample["id"] for sample in _load_samples()]
    assert len(event_ids) == len(set(event_ids))


def test_samples_share_device_and_have_increasing_sequence() -> None:
    samples = _load_samples()
    device_ids = {sample["dev"] for sample in samples}
    sequences = [sample["seq"] for sample in samples]

    assert len(device_ids) == 1
    assert sequences == list(range(1, len(samples) + 1))


def test_unknown_event_type_is_rejected(validator: Draft202012Validator) -> None:
    event = next(sample for sample in _load_samples() if sample["type"] == "session.lock")
    event["type"] = "future.unknown"
    assert not validator.is_valid(event)


def test_extra_envelope_field_is_rejected(validator: Draft202012Validator) -> None:
    event = next(sample for sample in _load_samples() if sample["type"] == "session.lock")
    event["unexpected"] = "field"
    assert not validator.is_valid(event)


def test_extra_payload_field_is_rejected(validator: Draft202012Validator) -> None:
    event = next(sample for sample in _load_samples() if sample["type"] == "session.lock")
    event["data"]["unexpected"] = "field"
    assert not validator.is_valid(event)


def test_payload_for_wrong_event_type_is_rejected(validator: Draft202012Validator) -> None:
    event = next(sample for sample in _load_samples() if sample["type"] == "session.lock")
    event["data"] = {"idle_threshold_s": 120}
    assert not validator.is_valid(event)


@pytest.mark.parametrize(
    "mutate",
    [
        pytest.param(lambda event: event.update(v=2), id="unsupported-version"),
        pytest.param(
            lambda event: event.update(id="00000000-0000-4000-8000-000000000000"),
            id="non-v7-event-id",
        ),
        pytest.param(lambda event: event.update(dev="not-a-uuid"), id="invalid-device-uuid"),
        pytest.param(lambda event: event.update(boot="not-a-uuid"), id="invalid-boot-uuid"),
        pytest.param(lambda event: event.update(seq=0), id="nonpositive-sequence"),
        pytest.param(lambda event: event.update(mono_ns=-1), id="negative-monotonic-time"),
        pytest.param(lambda event: event.update(tzo=841), id="out-of-range-offset"),
        pytest.param(
            lambda event: event.update(ts="2026-12-06T12:00:00Z"),
            id="non-millisecond-utc-time",
        ),
        pytest.param(lambda event: event.update(rv=0), id="nonpositive-redaction-version"),
    ],
)
def test_invalid_envelope_fields_are_rejected(
    validator: Draft202012Validator,
    mutate: Callable[[dict[str, Any]], None],
) -> None:
    event = copy.deepcopy(
        next(sample for sample in _load_samples() if sample["type"] == "session.lock")
    )
    mutate(event)
    assert not validator.is_valid(event)


def test_bad_title_mode_is_rejected(validator: Draft202012Validator) -> None:
    event = next(sample for sample in _load_samples() if sample["type"] == "app.focus")
    event["data"]["title_mode"] = "raw"
    assert not validator.is_valid(event)


def test_overlong_visit_duration_is_rejected(validator: Draft202012Validator) -> None:
    event = next(sample for sample in _load_samples() if sample["type"] == "web.visit")
    event["data"]["duration_s"] = 86_401
    assert not validator.is_valid(event)


def test_missing_envelope_field_is_rejected(validator: Draft202012Validator) -> None:
    event = next(sample for sample in _load_samples() if sample["type"] == "session.lock")
    del event["seq"]
    assert not validator.is_valid(event)


def test_validator_exposes_diagnostic_for_invalid_event(
    validator: Draft202012Validator,
) -> None:
    event = next(sample for sample in _load_samples() if sample["type"] == "session.lock")
    event["tzo"] = 900
    errors = list(validator.iter_errors(event))
    assert errors
    assert all(isinstance(error, ValidationError) for error in errors)
