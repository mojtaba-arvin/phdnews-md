"""Pure guards for race-safe PR preview publication and cleanup."""
from __future__ import annotations

import re
from typing import Any


SHA = re.compile(r"^[0-9a-f]{40}$")
ACTIONS = {"opened", "synchronize", "reopened", "closed"}


class LifecycleError(ValueError):
    pass


def validate_pr_state(
    *,
    action: str,
    pr: dict[str, Any],
    repository: str,
    expected_head_sha: str,
    expected_base_sha: str,
) -> None:
    if action not in ACTIONS:
        raise LifecycleError(f"unsupported PR lifecycle action: {action}")
    if not SHA.fullmatch(expected_head_sha) or not SHA.fullmatch(expected_base_sha):
        raise LifecycleError("expected PR head/base must be full lowercase commit SHAs")
    base = pr.get("base") or {}
    head = pr.get("head") or {}
    head_repo = head.get("repo") or {}
    if base.get("ref") != "main":
        raise LifecycleError("PR base ref changed during preview build; refusing stale deployment")
    if not SHA.fullmatch(base.get("sha") or ""):
        raise LifecycleError("PR base SHA is missing or malformed")
    if head_repo.get("full_name") != repository:
        raise LifecycleError("PR head repository changed; fork previews are not eligible")
    if head.get("sha") != expected_head_sha:
        raise LifecycleError("PR head changed during preview build; refusing stale deployment")
    if action == "closed":
        if pr.get("state") != "closed":
            raise LifecycleError("PR was reopened during cleanup; refusing stale removal")
        return
    if pr.get("state") != "open":
        raise LifecycleError("PR head/state changed during preview build; refusing stale deployment")
