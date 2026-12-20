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


from collections.abc import Callable
from threading import Lock
from urllib.parse import urlsplit


class CommentSubmissionController:
    """Local submission state machine around an injected, source-compatible transport.

    No automatic retry is performed: the remote worker's idempotency contract is
    unverified. A caller may offer a manual retry after failure, with the
    documented possibility of a duplicate if the server accepted a timed-out
    request.
    """

    def __init__(
        self,
        transport: Callable[[dict[str, str]], Any],
        on_submit: Callable[[], Any] | None = None,
    ) -> None:
        self._transport = transport
        self._on_submit = on_submit
        self._in_flight = Lock()
        self.sending = False
        self.text = ""
        self.error: str | None = None

    def submit(
        self,
        *,
        post_key: str | None,
        text: str,
        parent_key: str | None = None,
        default_tag_name: str | None = None,
    ) -> str:
        if not self._in_flight.acquire(blocking=False):
            return "already_sending"
        try:
            self.text = text
            try:
                payload = build_comment_request(
                    post_key=post_key,
                    text=text,
                    parent_key=parent_key,
                    default_tag_name=default_tag_name,
                )
            except ValueError:
                self.error = "invalid_input"
                return "invalid_input"

            self.sending = True
            self.error = None
            try:
                response = self._transport(payload)
            except Exception:
                self.error = "network_error"
                return "network_error"

            try:
                failed = comment_response_has_error(response)
            except ValueError:
                self.error = "invalid_response"
                return "invalid_response"
            if failed:
                self.error = "application_error"
                return "application_error"

            self.text = ""
            self.error = None
            if self._on_submit is not None:
                try:
                    self._on_submit()
                except Exception:
                    # The source client treats a successful response as success;
                    # a local callback exception must not restore the editor.
                    pass
            return "success"
        finally:
            self.sending = False
            self._in_flight.release()


def build_subscription_form(*, action_url: str, email: str) -> dict[str, Any]:
    """Describe the observed native Follow.it form without making a network call."""
    if not isinstance(action_url, str) or not action_url:
        raise ValueError("subscription action URL is required")
    try:
        parsed = urlsplit(action_url)
    except ValueError as exc:
        raise ValueError("subscription action URL must be a valid HTTP(S) URL") from exc
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("subscription action URL must be a valid HTTP(S) URL")
    if not isinstance(email, str) or not email:
        raise ValueError("subscription email is required")
    return {
        "method": "POST",
        "action": action_url,
        "target": "_blank",
        "fields": [
            {"name": "email", "type": "email", "required": True, "value": email}
        ],
    }
