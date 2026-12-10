"""Client and parsing helpers for the OpenCode Go usage endpoint.

This module deliberately has no Home Assistant imports so the parsing and the
HTTP contract can be unit-tested on their own.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

API_URL = "https://opencode.ai/inference/go/v1/usage"
REQUEST_TIMEOUT = 15

# The three meters the endpoint reports. "rolling" is the 5-hour window.
METER_KEYS: tuple[str, ...] = ("rolling", "weekly", "monthly")

STATUS_OK = "ok"
STATUS_RATE_LIMITED = "rate-limited"


class UsageError(Exception):
    """Base error for anything that goes wrong talking to the usage endpoint."""


class AuthError(UsageError):
    """The API key was rejected (HTTP 401)."""


class SubscriptionError(UsageError):
    """The key is valid but no active Go subscription covers it (HTTP 403)."""


class CannotConnectError(UsageError):
    """The endpoint could not be reached, or answered with something unexpected."""


@dataclass(frozen=True, slots=True)
class Meter:
    """One usage limit as reported by the API."""

    percent: int
    status: str
    resets_at: datetime | None

    @property
    def rate_limited(self) -> bool:
        """Return True once the limit is used up."""
        return self.status == STATUS_RATE_LIMITED


def parse_reset(value: Any) -> datetime | None:
    """Parse an ISO 8601 timestamp into an aware datetime (None when absent)."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    # fromisoformat() only learned to accept "Z" in 3.11, but being explicit
    # keeps the behaviour identical if this is ever vendored elsewhere.
    if text.endswith(("Z", "z")):
        text = f"{text[:-1]}+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def parse_usage(payload: Mapping[str, Any]) -> dict[str, Meter]:
    """Turn an endpoint payload into one Meter per limit.

    Unknown meters are ignored and missing ones are omitted, so a newly added
    limit upstream cannot break an existing installation.
    """
    if not isinstance(payload, Mapping):
        raise CannotConnectError("Unexpected payload: not an object")

    usage = payload.get("usage")
    if not isinstance(usage, Mapping):
        raise CannotConnectError("Unexpected payload: missing 'usage' object")

    meters: dict[str, Meter] = {}
    for key in METER_KEYS:
        raw = usage.get(key)
        if not isinstance(raw, Mapping):
            continue
        percent = raw.get("percent")
        if isinstance(percent, bool) or not isinstance(percent, (int, float)):
            continue
        status = raw.get("status")
        meters[key] = Meter(
            percent=int(max(0, min(100, percent))),
            status=str(status) if isinstance(status, str) else STATUS_OK,
            resets_at=parse_reset(raw.get("resetsAt")),
        )

    if not meters:
        raise CannotConnectError("Unexpected payload: no usage meters found")
    return meters


def _error_message(body: Any) -> str:
    """Extract a human-readable message from an API error body."""
    if isinstance(body, Mapping):
        error = body.get("error")
        if isinstance(error, Mapping):
            message = error.get("message")
            if isinstance(message, str) and message:
                return message
        message = body.get("message")
        if isinstance(message, str) and message:
            return message
    return ""


async def async_fetch_usage(session, api_key: str) -> dict[str, Meter]:
    """Fetch and parse the usage meters.

    ``session`` is a homeassistant aiohttp ClientSession (or any aiohttp
    session); it keeps this module importable without Home Assistant.
    """
    import aiohttp

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }
    try:
        async with session.get(
            API_URL,
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
        ) as response:
            status = response.status
            if status == 401:
                raise AuthError("API key rejected")
            if status == 403:
                try:
                    body = await response.json(content_type=None)
                except Exception:
                    body = None
                raise SubscriptionError(
                    _error_message(body) or "No active OpenCode Go subscription"
                )
            if status != 200:
                raise CannotConnectError(f"HTTP {status} from usage endpoint")
            payload = await response.json(content_type=None)
    except UsageError:
        raise
    except (TimeoutError, aiohttp.ClientError) as err:
        raise CannotConnectError(str(err) or err.__class__.__name__) from err
    except ValueError as err:
        raise CannotConnectError("Response was not valid JSON") from err

    return parse_usage(payload)
