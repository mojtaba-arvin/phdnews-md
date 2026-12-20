"""Source-faithful local validation for the legacy comment submission payload.

This module does not call the remote comment worker or claim its server contract.
"""
from __future__ import annotations

from typing import Any

COMMENT_POST_KEY_FALLBACK = "964e"
COMMENT_TEXT_MIN_LENGTH = 1
COMMENT_TEXT_MAX_LENGTH = 280
COMMENT_REQUEST_FIELDS = frozenset({"p", "t", "c", "t0"})


def build_comment_request(
    *,
    post_key: str | None,
    text: str,
    parent_key: str | None = None,
    default_tag_name: str | None = None,
) -> dict[str, str]:
    """Build the exact JSON fields emitted by the preserved client component."""
    payload = {
        "p": post_key or COMMENT_POST_KEY_FALLBACK,
        "t": text,
    }
    if parent_key and parent_key != "no":
        payload["c"] = parent_key
    if default_tag_name:
        payload["t0"] = default_tag_name
    validate_comment_request(payload)
    return payload


def validate_comment_request(payload: Any) -> None:
    """Validate the source-observed comment request envelope without rewriting it."""
    if not isinstance(payload, dict):
        raise ValueError("comment request must be an object")

    extra = set(payload) - COMMENT_REQUEST_FIELDS
    if extra:
        raise ValueError(f"unsupported comment request fields: {sorted(extra)}")

    missing = {"p", "t"} - set(payload)
    if missing:
        raise ValueError(f"missing comment request fields: {sorted(missing)}")

    post_key = payload["p"]
    if not isinstance(post_key, str) or not post_key:
        raise ValueError("p must be a non-empty string")

    text = payload["t"]
    if not isinstance(text, str):
        raise ValueError("t must be a string")
    if not COMMENT_TEXT_MIN_LENGTH <= len(text) <= COMMENT_TEXT_MAX_LENGTH:
        raise ValueError("t must contain between 1 and 280 characters")

    for field in ("c", "t0"):
        if field in payload and (not isinstance(payload[field], str) or not payload[field]):
            raise ValueError(f"{field} must be a non-empty string when present")


def comment_response_has_error(response: Any) -> bool:
    """Mirror the legacy client's truthiness check for response.data.hasError.

    A non-object response is invalid. The worker's full response schema remains
    unverified; this helper models only the client's observed hasError branch.
    """
    if not isinstance(response, dict):
        raise ValueError("comment response data must be an object")
    value = response.get("hasError")
    if value is None or value is False:
        return False
    if isinstance(value, (int, float)) and value == 0:
        return False
    if isinstance(value, str) and value == "":
        return False
    return True
