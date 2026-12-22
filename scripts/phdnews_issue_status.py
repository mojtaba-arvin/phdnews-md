from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


OPERATIONS = {
    "Create": "content:create",
    "Update": "content:update",
    "Repair": "content:repair",
    "Archive (logical deletion — pending Issue #326)": "content:delete",
}
ENTITIES = {
    "Article": "entity:article",
    "Author": "entity:author",
    "Media asset": "entity:media",
    "Category, tag, or topic": "entity:taxonomy",
    "Discussion entry": "entity:discussion",
    "Relationship": "entity:relationship",
    "Site or presentation configuration": "entity:site-config",
}
STATUS_LABELS = (
    "status:received",
    "status:processing",
    "status:validation-failed",
    "status:ready",
    "status:blocked",
    "status:merged",
)
CONTENT_LABEL_PREFIXES = ("content:", "entity:")


class IssueFormError(Exception):
    pass


def extract_section(body: str, heading: str) -> str:
    pattern = rf"(?ms)^### {re.escape(heading)}\s*\n(.*?)(?=^### |\Z)"
    match = re.search(pattern, body)
    if not match:
        return ""
    value = match.group(1).strip()
    if value in {"_No response_", "No response"}:
        return ""
    return value


def parse_content_request_issue(issue: dict[str, Any]) -> dict[str, str] | None:
    if issue.get("pull_request") or issue.get("state") != "open":
        return None
    if not str(issue.get("title", "")).startswith("content: "):
        return None
    body = str(issue.get("body", ""))
    operation = extract_section(body, "Content operation")
    entity = extract_section(body, "Content type")
    if operation not in OPERATIONS or entity not in ENTITIES:
        raise IssueFormError("content request form has an unknown operation or content type")
    return {"operation_label": OPERATIONS[operation], "entity_label": ENTITIES[entity]}


def choose_existing_status(labels: set[str]) -> str:
    # Preserve the most advanced state on Issue edits; never reset processing/ready/merged to received.
    priority = (
        "status:merged",
        "status:blocked",
        "status:validation-failed",
        "status:ready",
        "status:processing",
        "status:received",
    )
    return next((label for label in priority if label in labels), "status:received")


def run_command(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        text=True,
        capture_output=True,
        check=check,
    )


def gh_json(args: list[str]) -> Any:
    result = run_command(["gh", *args])
    return json.loads(result.stdout or "null")


def sync_issue_labels(repository: str, issue_number: int, classification: dict[str, str]) -> list[str]:
    current = gh_json(
        ["issue", "view", str(issue_number), "--repo", repository, "--json", "labels"]
    )
    existing = {
        str(item.get("name"))
        for item in (current.get("labels", []) if isinstance(current, dict) else [])
        if isinstance(item, dict) and item.get("name")
    }
    desired_status = choose_existing_status(existing)
    desired = {
        classification["operation_label"],
        classification["entity_label"],
        desired_status,
    }
    managed_existing = {
        label for label in existing
        if label.startswith(CONTENT_LABEL_PREFIXES) or label in STATUS_LABELS
    }
    add = sorted(desired - existing)
    remove = sorted(managed_existing - desired)
    if not add and not remove:
        return sorted(desired)
    command = ["gh", "issue", "edit", str(issue_number), "--repo", repository]
    for label in add:
        command.extend(["--add-label", label])
    for label in remove:
        command.extend(["--remove-label", label])
    run_command(command)
    return sorted(desired)


def main() -> int:
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if not event_path:
        print("GITHUB_EVENT_PATH is not available")
        return 1
    event = json.loads(Path(event_path).read_text(encoding="utf-8"))
    issue = event.get("issue") or {}
    try:
        classification = parse_content_request_issue(issue)
    except IssueFormError as error:
        print(f"Invalid content request form: {error}")
        return 1
    if classification is None:
        print("Ignoring non-content-request Issue")
        return 0
    repository = str((event.get("repository") or {}).get("full_name", ""))
    issue_number = int(issue.get("number", 0))
    if not repository or issue_number < 1:
        print("Issue event is missing repository or issue number")
        return 1
    labels = sync_issue_labels(repository, issue_number, classification)
    print("Synchronized content request labels: " + ", ".join(labels))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
