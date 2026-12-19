"""Versioned security policy for canonical Markdown and imported legacy HTML."""
from __future__ import annotations

import html
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT / "schemas/phdnews/content-security-policy-v1.json"
POLICY_ID = "phdnews-content-security"
POLICY_VERSION = 1

STANDARD_SCHEMES = {"http", "https", "mailto", "tel", "phdnews"}
USER_GENERATED_SCHEMES = {"http", "https", "phdnews"}
TYPED_MEDIA = re.compile(r"^phdnews://media/[A-Za-z0-9._-]+$")
TYPED_LINK = re.compile(
    r"^phdnews://(?:tag|category|article|media)/[A-Za-z0-9._-]+"
    r"(?:#[A-Za-z0-9._:-]+)?$"
)
RAW_HTML_TAG = re.compile(
    r"</?\s*[A-Za-z][A-Za-z0-9-]*(?:\s+[^<>]*?)?\s*/?>",
    re.IGNORECASE,
)
RAW_HTML_MARKUP = re.compile(r"<!--|-->|<!DOCTYPE|<!\[CDATA\[|<\?", re.IGNORECASE)
INLINE_LINK = re.compile(
    r"(!?)\[[^\]\n]*\]\(\s*(?:<([^>\n]+)>|([^\s)]+))",
    re.MULTILINE,
)
REFERENCE_DEFINITION = re.compile(
    r"^\s{0,3}\[([^\]]+)\]:\s*(?:<([^>\n]+)>|([^\s]+))",
    re.MULTILINE,
)
IMAGE_REFERENCE = re.compile(r"!\[[^\]\n]*\]\[([^\]\n]*)\]")
AUTOLINK = re.compile(r"<([A-Za-z][A-Za-z0-9+.-]*:[^<>\s]+)>")


def _without_code(source: str) -> str:
    lines = (source or "").splitlines()
    kept = []
    fence_char = None
    fence_size = 0
    for line in lines:
        match = re.match(r"^ {0,3}(\x60{3,}|~{3,})", line)
        if fence_char is None and match:
            marker = match.group(1)
            fence_char, fence_size = marker[0], len(marker)
            continue
        if fence_char is not None:
            close = re.match(r"^ {0,3}([\x60~]+)\s*$", line)
            if close and close.group(1)[0] == fence_char and len(close.group(1)) >= fence_size:
                fence_char, fence_size = None, 0
            continue
        kept.append(line)
    text = "\n".join(kept)
    return re.sub(r"(?<!\x60)\x60+[^\x60\n]*\x60+(?!\x60)", "", text)


def validate_url_destination(value: str, *, user_generated: bool = False) -> str | None:
    """Return a rejection reason, or None when the destination is safe."""
    if not isinstance(value, str) or not value:
        return "empty_url"
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in value):
        return "control_character_in_url"
    decoded = html.unescape(value).strip()
    if not decoded:
        return "empty_url"
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in decoded):
        return "control_character_in_url"
    for _ in range(4):
        next_value = unquote(decoded)
        if next_value == decoded:
            break
        decoded = next_value
    decoded = html.unescape(decoded).strip()
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in decoded):
        return "encoded_control_character_in_url"
    if decoded.startswith("#"):
        return None if re.fullmatch(r"#[A-Za-z0-9._:-]*", decoded) else "malformed_fragment"
    if decoded.startswith("//"):
        return "protocol_relative_url"
    try:
        parsed = urlsplit(decoded)
    except ValueError:
        return "malformed_url"
    scheme = parsed.scheme.lower()
    allowed = USER_GENERATED_SCHEMES if user_generated else STANDARD_SCHEMES
    if scheme not in allowed:
        return "unsupported_or_unsafe_scheme"
    if scheme in {"http", "https"}:
        if not parsed.hostname:
            return "http_url_missing_host"
        if parsed.username is not None or parsed.password is not None:
            return "http_url_contains_credentials"
        try:
            _ = parsed.port
        except ValueError:
            return "http_url_has_invalid_port"
        if not re.fullmatch(r"[A-Za-z0-9.-]+", parsed.hostname):
            return "http_url_has_invalid_host"
    elif scheme in {"mailto", "tel"}:
        if user_generated:
            return "user_generated_contact_scheme_not_allowed"
        if not parsed.path or parsed.netloc:
            return "malformed_contact_url"
    elif scheme == "phdnews":
        if not TYPED_LINK.fullmatch(decoded):
            return "malformed_typed_internal_url"
    return None


def validate_markdown_body(body: str, record_type: str, path: str) -> list[str]:
    """Validate Markdown before storage or renderer consumption."""
    errors = []
    source = _without_code(body or "")
    user_generated = record_type == "discussion_entry"

    if RAW_HTML_MARKUP.search(source) or RAW_HTML_TAG.search(source):
        errors.append(f"{path}: raw HTML is forbidden in canonical Markdown")

    image_reference_labels = {
        label.casefold() for label in IMAGE_REFERENCE.findall(source)
    }
    destinations: list[tuple[str, bool]] = []
    for match in INLINE_LINK.finditer(source):
        destinations.append((match.group(2) or match.group(3) or "", bool(match.group(1))))
    for match in REFERENCE_DEFINITION.finditer(source):
        label = match.group(1).casefold()
        destinations.append((match.group(2) or match.group(3) or "", label in image_reference_labels))
    for match in AUTOLINK.finditer(source):
        destinations.append((match.group(1), False))

    seen = set()
    for destination, is_image in destinations:
        marker = (destination, is_image)
        if marker in seen:
            continue
        seen.add(marker)
        reason = validate_url_destination(destination, user_generated=user_generated)
        if reason:
            errors.append(f"{path}: unsafe Markdown destination {destination!r}: {reason}")
            continue
        if is_image:
            if user_generated:
                errors.append(f"{path}: images are forbidden in user-generated discussion content")
            elif not TYPED_MEDIA.fullmatch(html.unescape(destination)):
                errors.append(f"{path}: canonical images must use phdnews://media typed references")
    return errors


def load_policy() -> dict:
    import json
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    if policy.get("policy_id") != POLICY_ID or policy.get("policy_version") != POLICY_VERSION:
        raise ValueError("content security policy identity/version mismatch")
    return policy
