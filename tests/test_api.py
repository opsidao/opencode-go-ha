"""Tests for the pure parsing layer (no Home Assistant needed)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from custom_components.opencode_go.api import (
    CannotConnectError,
    Meter,
    parse_reset,
    parse_usage,
)

from .conftest import RATE_LIMITED_PAYLOAD, USAGE_PAYLOAD


def test_parse_usage_reads_all_three_meters() -> None:
    """All three documented meters are parsed."""
    meters = parse_usage(USAGE_PAYLOAD)

    assert set(meters) == {"rolling", "weekly", "monthly"}
    assert meters["rolling"].percent == 2
    assert meters["weekly"].status == "ok"
    assert meters["monthly"].rate_limited is False


def test_parse_usage_marks_rate_limited() -> None:
    """A rate-limited meter is reported as such."""
    meters = parse_usage(RATE_LIMITED_PAYLOAD)

    assert meters["weekly"].percent == 100
    assert meters["weekly"].rate_limited is True
    assert meters["monthly"].rate_limited is False


def test_parse_usage_keeps_reset_times_in_utc() -> None:
    """resetsAt is an aware UTC datetime."""
    meters = parse_usage(USAGE_PAYLOAD)

    assert meters["weekly"].resets_at == datetime(2026, 12, 14, tzinfo=UTC)


def test_parse_reset_handles_junk() -> None:
    """Unparseable or absent timestamps become None instead of raising."""
    assert parse_reset(None) is None
    assert parse_reset("") is None
    assert parse_reset("not-a-date") is None
    assert parse_reset(1234) is None
    assert parse_reset("2026-12-14T00:00:00") == datetime(2026, 12, 14, tzinfo=UTC)


def test_parse_usage_tolerates_unknown_and_missing_meters() -> None:
    """Extra meters are ignored; a missing one does not break the rest."""
    payload = {
        "usage": {
            "rolling": {"status": "ok", "percent": 5},
            "daily_future_meter": {"status": "ok", "percent": 99},
        }
    }

    meters = parse_usage(payload)

    assert set(meters) == {"rolling"}
    assert meters["rolling"].resets_at is None


def test_parse_usage_clamps_percent() -> None:
    """Percentages outside 0-100 (or non numeric) are normalised or skipped."""
    payload = {
        "usage": {
            "rolling": {"status": "ok", "percent": 140},
            "weekly": {"status": "ok", "percent": "12"},
            "monthly": {"status": "ok", "percent": None},
        }
    }

    meters = parse_usage(payload)

    assert meters["rolling"].percent == 100
    assert "weekly" not in meters
    assert "monthly" not in meters


@pytest.mark.parametrize("payload", [{}, {"usage": {}}, [], {"usage": "nope"}])
def test_parse_usage_rejects_wrong_shapes(payload) -> None:
    """Payloads without usable meters raise CannotConnectError."""
    with pytest.raises(CannotConnectError):
        parse_usage(payload)


def test_meter_is_comparable() -> None:
    """Meter is a frozen dataclass, so equality works for assertions."""
    assert Meter(percent=1, status="ok", resets_at=None) == Meter(1, "ok", None)
