from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import phdnews_content as content_module
from scripts import phdnews_content_request_preview as content_preview
from scripts import phdnews_content_request_validation as request_validation

ROOT = Path(__file__).resolve().parents[1]
REQUEST_SCHEMA_PATH = ROOT / "schemas" / "phdnews" / "content-write-request-v1.schema.json"
REQUEST_MARKER = "content-write:v1"
RESULT_MARKER = "content-write-result:v1"
RESULT_TERMINAL = {"MERGED", "STALE_BASE", "REJECTED", "CONFLICT", "BLOCKED_REFERENCES"}
STATUS_LABELS = ("status:received", "status:processing", "status:validation-failed", "status:ready", "status:merged", "status:blocked")
OPERATION_LABELS = {"create": "content:create", "update": "content:update", "repair": "content:repair", "archive": "content:delete", "delete": "content:delete"}
ENTITY_LABELS = {
    "article": "entity:article", "author": "entity:author", "media_asset": "entity:media",
    "category": "entity:taxonomy", "tag": "entity:taxonomy", "topic": "entity:taxonomy",
    "discussion_entry": "entity:discussion", "relationship": "entity:relationship",
    "page_definition": "entity:site-config", "menu": "entity:site-config", "icon": "entity:site-config",
    "icon_map": "entity:site-config", "migration_exception": "entity:site-config",
    "design_token": "entity:site-config", "theme": "entity:site-config",
    "responsive_contract": "entity:site-config", "site_setting": "entity:site-config",
    "creative": "entity:site-config", "placement": "entity:site-config",
}
CLASSIFICATION_LABELS = tuple(sorted(set(OPERATION_LABELS.values()) | set(ENTITY_LABELS.values())))
WORKFLOWS = ("canonical-database.yml", "policy.yml", "database-preview-validation.yml")
REQUEST_METADATA_KEYS = {
    "request_id": "Content-Write-Request",
    "payload_sha256": "Payload-SHA256",
    "expected_base_sha": "Expected-Base-SHA",
}
SAFE_PATH_PREFIXES = ("database/records/", "database/relationships/")


class RequestError(Exception):
    pass


class ValidationFailure(Exception):
    pass


def run_command(
    args: list[str],
    *,
    cwd: Path = ROOT,
    env: dict[str, str] | None = None,
    check: bool = True,
    timeout: int | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        cwd=cwd,
        env=env,
        text=True,
        capture_output=True,
        check=check,
        timeout=timeout,
    )


def load_request_schema(path: Path = REQUEST_SCHEMA_PATH) -> dict[str, Any]:
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


def validate_request(request: Any, schema_path: Path = REQUEST_SCHEMA_PATH) -> dict[str, Any]:
    if not isinstance(request, dict):
        raise RequestError("request payload must be a JSON object")
    validator = Draft202012Validator(load_request_schema(schema_path))
    errors = sorted(
        validator.iter_errors(request),
        key=lambda error: tuple(str(part) for part in error.absolute_path),
    )
    if errors:
        error = errors[0]
        location = ".".join(str(part) for part in error.absolute_path) or "$"
        raise RequestError(f"invalid request at {location}: {error.message}")
    if request["operation"] == "create":
        record = request["record"]
        if record.get("type") != request["type"]:
            raise RequestError("request type must match record.type")
        if not isinstance(record.get("id"), str):
            raise RequestError("create record must include a stable string id")
    return request


def parse_request_comment(body: str) -> dict[str, Any]:
    lines = body.splitlines()
    marker = lines[0].strip() if lines else ""
    if marker == REQUEST_MARKER:
        schema_path = REQUEST_SCHEMA_PATH
    elif marker == "content-delete:v1":
        schema_path = ROOT / "schemas" / "phdnews" / "content-delete-request-v1.schema.json"
    else:
        raise RequestError("comment must begin with content-write:v1 or content-delete:v1")
    if len(lines) < 2 or not "\n".join(lines[1:]).strip():
        raise RequestError(f"request JSON is missing after the {marker} marker")
    try:
        request = json.loads("\n".join(lines[1:]))
    except json.JSONDecodeError as error:
        raise RequestError(f"request JSON is invalid: {error.msg}") from error
    return validate_request(request, schema_path)


def validate_request_target_type(request: dict[str, Any]) -> None:
    if request["operation"] == "create":
        return
    records, errors = content_module.load_dataset()
    if errors:
        raise RequestError("canonical dataset cannot be safely indexed: " + "; ".join(errors[:10]))
    entry = records.get(request["id"])
    if entry is None:
        raise RequestError(f"record does not exist: {request['id']}")
    existing = entry[0]
    if existing.get("type") != request["type"]:
        raise RequestError(
            f"request type {request['type']} does not match existing record type {existing.get('type')}"
        )


def canonical_payload_sha256(request: dict[str, Any]) -> str:
    encoded = json.dumps(
        request,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_branch_name(issue_number: int, request_id: str) -> str:
    if issue_number < 1:
        raise RequestError("issue number must be positive")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+){1,6}", request_id):
        raise RequestError("request_id is not branch-safe")
    return f"feat/issue-{issue_number}-content-write-{request_id}"


def request_record_id(request: dict[str, Any]) -> str:
    if request["operation"] == "create":
        return request["record"]["id"]
    return request["id"]


def commit_subject(request: dict[str, Any]) -> str:
    record_id = request_record_id(request)
    suffix = record_id.split(":", 1)[-1].lower()
    suffix = re.sub(r"[^a-z0-9._-]+", "-", suffix).strip("-._")
    suffix = (suffix or request["request_id"])[:24].rstrip("-._")
    action = request["operation"]
    prefix = "feat" if action == "create" else "fix"
    return f"{prefix}(database): {action} {request['type']} {suffix}"


def commit_metadata(request: dict[str, Any], payload_sha256: str) -> str:
    return "\n".join(
        (
            f"Content-Write-Request: {request['request_id']}",
            f"Payload-SHA256: {payload_sha256}",
            f"Expected-Base-SHA: {request['expected_base_sha']}",
        )
    )


def parse_metadata(text: str) -> dict[str, str]:
    metadata: dict[str, str] = {}
    reverse = {value: key for key, value in REQUEST_METADATA_KEYS.items()}
    for line in text.splitlines():
        if ":" not in line:
            continue
        label, value = line.split(":", 1)
        key = reverse.get(label.strip())
        if key:
            metadata[key] = value.strip()
    return metadata


def metadata_matches(
    metadata: dict[str, str] | None,
    request_id: str,
    payload_sha256: str,
    expected_base_sha: str,
) -> bool:
    if not metadata:
        return False
    return (
        metadata.get("request_id") == request_id
        and metadata.get("payload_sha256") == payload_sha256
        and metadata.get("expected_base_sha") == expected_base_sha
    )


def parse_result_comment(body: str) -> dict[str, Any] | None:
    lines = body.splitlines()
    if not lines or lines[0].strip() != RESULT_MARKER:
        return None
    try:
        value = json.loads("\n".join(lines[1:]))
    except (json.JSONDecodeError, TypeError):
        return None
    return value if isinstance(value, dict) else None


def idempotency_decision(
    *,
    request_id: str,
    payload_sha256: str,
    expected_base_sha: str,
    prior_result: dict[str, Any] | None = None,
    existing_pr_metadata: dict[str, str] | None = None,
    existing_branch_metadata: dict[str, str] | None = None,
) -> str:
    retry_previous = False
    if prior_result:
        if prior_result.get("request_id") == request_id and prior_result.get("payload_sha256") != payload_sha256:
            return "conflict"
        if prior_result.get("request_id") == request_id:
            status = prior_result.get("status")
            if status in RESULT_TERMINAL:
                return "done"
            retry_previous = status in {"ERROR", "VALIDATION_FAILED"}
    if existing_pr_metadata is not None:
        return (
            "existing_pr"
            if metadata_matches(existing_pr_metadata, request_id, payload_sha256, expected_base_sha)
            else "conflict"
        )
    if existing_branch_metadata is not None:
        return (
            "resume_branch"
            if metadata_matches(existing_branch_metadata, request_id, payload_sha256, expected_base_sha)
            else "conflict"
        )
    return "retry" if retry_previous else "new"


def authorized_issue_comment(event: dict[str, Any]) -> bool:
    issue = event.get("issue") or {}
    comment = event.get("comment") or {}
    repository = event.get("repository") or {}
    owner = repository.get("owner") or {}
    actor = comment.get("user") or {}
    try:
        trusted = int(owner.get("id", -1)) == int(actor.get("id", -2))
    except (TypeError, ValueError):
        trusted = False
    body = str(comment.get("body", ""))
    return (
        trusted
        and issue.get("state") == "open"
        and not issue.get("pull_request")
        and (
            body.startswith(REQUEST_MARKER)
            or body.startswith("content-delete:v1")
            or body.startswith("content-delete-approval:v1")
        )
    )


def gh_json(args: list[str]) -> Any:
    result = run_command(["gh", *args])
    return json.loads(result.stdout or "null")


def publish_request_preview(
    repository: str,
    issue_number: int,
    issue_body: str,
    request: dict[str, Any],
    records: dict[str, Any],
) -> str:
    live_issue = gh_json(["api", f"repos/{repository}/issues/{issue_number}"])
    live_body = live_issue.get("body") if isinstance(live_issue, dict) else issue_body
    current_body = str(live_body or "")
    issue_title = live_issue.get("title") if isinstance(live_issue, dict) else ""
    require_form = str(issue_title or "").strip().casefold().startswith("content:")
    form_errors = request_validation.validate_issue_form_payload(
        current_body, request, records, require_form=require_form
    )
    validation_rows, link_errors = request_validation.build_link_media_validation_rows(request, records)
    if form_errors or link_errors:
        details = "\n".join(f"- {error}" for error in form_errors[:8])
        report = request_validation.format_link_media_validation_report(validation_rows, link_errors)
        raise content_preview.PreviewError(
            "Issue Form or link/media validation failed before branch creation. Correct the named form "
            "field, payload value, or reference. A changed payload requires a new request_id and the current "
            "expected_base_sha; retry the same request_id only when the payload SHA-256 is unchanged.\n"
            + details
            + "\n\n"
            + report
        )
    preview = content_preview.render_preview(request, records)
    updated_body = content_preview.replace_preview_block(current_body, preview)
    content_preview.verify_preview_block(
        updated_body, request, records, require_form=require_form
    )
    if updated_body != current_body:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".json",
            prefix="phdnews-content-preview-",
            dir=os.environ.get("RUNNER_TEMP", "/tmp"),
            delete=False,
        ) as handle:
            json.dump({"body": updated_body}, handle, ensure_ascii=False)
            input_path = Path(handle.name)
        try:
            run_command(
                [
                    "gh",
                    "api",
                    f"repos/{repository}/issues/{issue_number}",
                    "--method",
                    "PATCH",
                    "--input",
                    str(input_path),
                ]
            )
        finally:
            try:
                input_path.unlink()
            except FileNotFoundError:
                pass

    readback = gh_json(["api", f"repos/{repository}/issues/{issue_number}"])
    actual_body = readback.get("body") if isinstance(readback, dict) else None
    content_preview.verify_preview_block(
        str(actual_body or ""), request, records, require_form=require_form
    )
    return str(actual_body)


def get_issue_comments(repository: str, issue_number: int) -> list[dict[str, Any]]:
    pages = gh_json(
        [
            "api",
            "--paginate",
            "--slurp",
            f"repos/{repository}/issues/{issue_number}/comments?per_page=100",
        ]
    )
    comments: list[dict[str, Any]] = []
    if isinstance(pages, list):
        for page in pages:
            if isinstance(page, list):
                comments.extend(item for item in page if isinstance(item, dict))
            elif isinstance(page, dict):
                comments.append(page)
    return comments


def set_issue_status(repository: str, issue_number: int, status: str) -> None:
    label = f"status:{status}"
    if label not in STATUS_LABELS:
        raise RequestError(f"unknown content request status: {status}")
    current = gh_json(
        ["issue", "view", str(issue_number), "--repo", repository, "--json", "labels"]
    )
    existing = {
        str(item.get("name"))
        for item in (current.get("labels", []) if isinstance(current, dict) else [])
        if isinstance(item, dict) and item.get("name")
    }
    remove = [item for item in STATUS_LABELS if item in existing and item != label]
    if label in existing and not remove:
        return
    command = ["gh", "issue", "edit", str(issue_number), "--repo", repository, "--add-label", label]
    for item in remove:
        command.extend(["--remove-label", item])
    run_command(command)


def set_issue_classification(repository: str, issue_number: int, request: dict[str, Any]) -> None:
    """Apply exactly one operation and one entity label without disturbing other labels."""
    operation_label = OPERATION_LABELS.get(str(request.get("operation", "")))
    entity_label = ENTITY_LABELS.get(str(request.get("type", "")))
    if not operation_label or not entity_label:
        raise RequestError("content request has no supported operation/entity label mapping")
    current = gh_json(["issue", "view", str(issue_number), "--repo", repository, "--json", "labels"])
    existing = {str(item.get("name")) for item in (current.get("labels", []) if isinstance(current, dict) else []) if isinstance(item, dict) and item.get("name")}
    desired = {operation_label, entity_label}
    remove = sorted((existing & set(CLASSIFICATION_LABELS)) - desired)
    add = sorted(desired - existing)
    if not add and not remove:
        return
    command = ["gh", "issue", "edit", str(issue_number), "--repo", repository]
    for label in add:
        command.extend(["--add-label", label])
    for label in remove:
        command.extend(["--remove-label", label])
    run_command(command)

def find_prior_result(comments: list[dict[str, Any]], request_id: str) -> dict[str, Any] | None:
    results: list[tuple[str, dict[str, Any]]] = []
    for comment in comments:
        user = comment.get("user") or {}
        if user.get("login") != "github-actions[bot]":
            continue
        result = parse_result_comment(str(comment.get("body", "")))
        if result and result.get("request_id") == request_id:
            results.append((str(comment.get("created_at", "")), result))
    return max(results, key=lambda item: item[0])[1] if results else None


def get_existing_pr(repository: str, branch: str) -> dict[str, Any] | None:
    prs = gh_json(
        [
            "pr",
            "list",
            "--repo",
            repository,
            "--head",
            branch,
            "--state",
            "all",
            "--json",
            "number,state,url,body,headRefOid",
        ]
    )
    if not isinstance(prs, list) or not prs:
        return None
    return prs[0]


def get_remote_sha(ref: str) -> str | None:
    result = run_command(["git", "ls-remote", "--heads", "origin", ref], check=True)
    line = result.stdout.strip().splitlines()
    return line[0].split()[0] if line else None


def get_main_sha() -> str:
    sha = get_remote_sha("refs/heads/main")
    if not sha:
        raise RequestError("could not resolve origin/main")
    return sha


def fetch_remote_branch(branch: str) -> None:
    run_command(["git", "fetch", "origin", f"refs/heads/{branch}:refs/remotes/origin/{branch}"])


def get_branch_metadata(branch: str) -> dict[str, str] | None:
    fetch_remote_branch(branch)
    message = run_command(["git", "show", "-s", "--format=%B", f"origin/{branch}"]).stdout
    return parse_metadata(message)


def verify_request_metadata_in_history(
    branch: str,
    expected_base_sha: str,
    request_id: str,
    payload_sha256: str,
) -> None:
    messages = run_command(
        ["git", "log", "--format=%B", f"{expected_base_sha}..origin/{branch}"]
    ).stdout.split("\n\n")
    if not any(
        metadata_matches(parse_metadata(message), request_id, payload_sha256, expected_base_sha)
        for message in messages
    ):
        raise RequestError("request metadata is missing from the existing PR commit history")


def verify_resumable_branch(branch: str, expected_base_sha: str, request_id: str, payload_sha256: str) -> None:
    metadata = get_branch_metadata(branch)
    if not metadata_matches(metadata, request_id, payload_sha256, expected_base_sha):
        raise RequestError("remote branch exists but its request metadata does not match")
    merge_base = run_command(["git", "merge-base", expected_base_sha, f"origin/{branch}"]).stdout.strip()
    if merge_base != expected_base_sha:
        raise RequestError("remote branch is not based on the request's expected main SHA")
    count = run_command(["git", "rev-list", "--count", f"{expected_base_sha}..origin/{branch}"]).stdout.strip()
    if count != "1":
        raise RequestError("resumable branch must contain exactly one request commit")
    subject = run_command(["git", "show", "-s", "--format=%s", f"origin/{branch}"]).stdout.strip()
    validation_command(["python3", "scripts/check_commit_message.py", "--message", subject], "resumable commit message validation")
    paths = run_command(["git", "diff", "--name-only", f"{expected_base_sha}..origin/{branch}"]).stdout.splitlines()
    if len(paths) != 1 or not paths[0].startswith(SAFE_PATH_PREFIXES):
        raise RequestError("resumable branch must contain exactly one canonical record path")


def build_cli_payload(request: dict[str, Any]) -> dict[str, Any]:
    if request["operation"] == "create":
        payload: dict[str, Any] = {"record": request["record"]}
    elif request["operation"] == "delete":
        approval = dict(request.get("approval", {}))
        approval.update({
            "request_id": request["request_id"],
            "payload_sha256": request["payload_sha256"],
            "expected_base_sha": request["expected_base_sha"],
        })
        payload = {"approval": approval}
    else:
        payload = {"patch": request["patch"]}
    if "body" in request:
        payload["body"] = request["body"]
    return payload


def run_content_cli(request: dict[str, Any]) -> str:
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        suffix=".json",
        prefix="phdnews-content-write-",
        dir=os.environ.get("RUNNER_TEMP", "/tmp"),
        delete=False,
    ) as handle:
        json.dump(build_cli_payload(request), handle, ensure_ascii=False, indent=2)
        input_path = handle.name

    cli_operation = (
        "delete" if request["operation"] == "delete"
        else "update" if request["operation"] in {"repair", "archive"}
        else request["operation"]
    )
    command = ["python3", "scripts/phdnews_content.py", cli_operation]
    if request["operation"] == "create":
        command.extend(["--type", request["type"]])
    else:
        command.extend(["--id", request["id"]])
        if request.get("expected_record_sha256"):
            command.extend(["--expected-record-sha256", request["expected_record_sha256"]])
        if request["operation"] == "delete":
            command.extend([
                "--request-id", request["request_id"],
                "--payload-sha256", request["payload_sha256"],
                "--mode", request["delete_mode"],
            ])
    command.extend(["--expected-base-sha", request["expected_base_sha"], "--input", input_path])
    try:
        result = run_command(command)
    except subprocess.CalledProcessError as error:
        details = ((error.stdout or "") + "\n" + (error.stderr or ""))[-3000:]
        raise ValidationFailure(f"content CLI rejected the request: {details}") from error
    try:
        output = json.loads(result.stdout.strip())
    except json.JSONDecodeError as error:
        raise ValidationFailure(f"content CLI did not return JSON: {result.stdout[-1000:]}") from error
    expected_action = (
        "created" if request["operation"] == "create"
        else "archived" if request["operation"] == "delete" and request["delete_mode"] == "logical"
        else "deleted" if request["operation"] == "delete"
        else "updated"
    )
    current_branch = run_command(["git", "branch", "--show-current"]).stdout.strip()
    if (
        output.get("action") != expected_action
        or output.get("id") != request_record_id(request)
        or output.get("expected_base_sha") != request["expected_base_sha"]
        or output.get("branch") != current_branch
        or (
            request["operation"] == "delete"
            and (
                output.get("request_id") != request["request_id"]
                or output.get("payload_sha256") != request["payload_sha256"]
            )
        )
    ):
        raise ValidationFailure("content CLI result does not match the authorized request context")
    record_path = output.get("path")
    if not isinstance(record_path, str):
        raise ValidationFailure("content CLI did not return a canonical record path")
    path = Path(record_path)
    if path.is_absolute():
        try:
            path = path.relative_to(ROOT)
        except ValueError as error:
            raise ValidationFailure("content CLI returned a path outside the repository") from error
    normalized = path.as_posix()
    if path.is_absolute() or ".." in path.parts or not normalized.startswith(SAFE_PATH_PREFIXES):
        raise ValidationFailure("content CLI returned a non-canonical destination path")
    return normalized


def validation_command(
    args: list[str],
    label: str,
    timeout: int | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    try:
        return run_command(args, timeout=timeout, env=env)
    except subprocess.CalledProcessError as error:
        details = ((error.stdout or "") + "\n" + (error.stderr or ""))[-4000:]
        raise ValidationFailure(f"{label} failed: {details}") from error


def validate_commit_history(base_sha: str, head_ref: str) -> None:
    commits = run_command(["git", "rev-list", "--reverse", f"{base_sha}..{head_ref}"]).stdout.splitlines()
    for commit in commits:
        message = run_command(["git", "show", "-s", "--format=%B", commit]).stdout
        validation_command(
            ["python3", "scripts/check_commit_message.py", "--message", message],
            f"commit message validation for {commit[:12]}",
        )


def validate_worktree(
    branch: str,
    pr_body: str,
    subject: str,
    expected_base_sha: str | None = None,
) -> None:
    status_before = run_command(["git", "status", "--porcelain", "--untracked-files=all"]).stdout
    validation_command(["python3", "scripts/phdnews_content.py", "validate"], "canonical database validation")
    tests = validation_command(["make", "test"], "repository test suite", timeout=2400)
    if tests.stdout:
        print(tests.stdout[-5000:])
    if tests.stderr:
        print(tests.stderr[-2000:])
    validation_command(["git", "diff", "--check"], "git diff check")
    validation_command(["python3", "scripts/check_commit_message.py", "--message", subject], "commit message validation")
    env = os.environ.copy()
    env["GITHUB_HEAD_REF"] = branch
    env["GITHUB_PR_BODY"] = pr_body
    env["GITHUB_REPOSITORY"] = os.environ["GITHUB_REPOSITORY"]
    env["GITHUB_TOKEN"] = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN", "")
    validation_command(["python3", "scripts/check_branch_name.py", "--check-issue"], "branch and linked issue validation", env=env)
    if expected_base_sha:
        validate_commit_history(expected_base_sha, "HEAD")
    status_after = run_command(["git", "status", "--porcelain", "--untracked-files=all"]).stdout
    if status_after != status_before:
        raise ValidationFailure("validation changed the request worktree")


def result_comment_body(result: dict[str, Any]) -> str:
    return RESULT_MARKER + "\n" + json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2)


def post_result(repository: str, issue_number: int, result: dict[str, Any]) -> None:
    body = result_comment_body(result)
    request_id = result.get("request_id")
    comments = get_issue_comments(repository, issue_number)
    existing: list[dict[str, Any]] = []
    for comment in comments:
        user = comment.get("user") or {}
        if user.get("login") != "github-actions[bot]":
            continue
        prior = parse_result_comment(str(comment.get("body", "")))
        if prior and prior.get("request_id") == request_id and comment.get("id"):
            existing.append(comment)
    if existing:
        target = max(existing, key=lambda item: str(item.get("created_at", "")))
        run_command(
            [
                "gh",
                "api",
                f"repos/{repository}/issues/comments/{target['id']}",
                "--method",
                "PATCH",
                "-f",
                f"body={body}",
            ]
        )
        return
    run_command(
        [
            "gh",
            "api",
            f"repos/{repository}/issues/{issue_number}/comments",
            "--method",
            "POST",
            "-f",
            f"body={body}",
        ]
    )


def record_path_from_pr_body(body: str) -> str:
    for line in body.splitlines():
        if line.startswith("- Canonical path:"):
            value = line.split(":", 1)[1].strip()
            path = Path(value)
            if path.is_absolute() or ".." in path.parts or not path.as_posix().startswith(SAFE_PATH_PREFIXES):
                raise RequestError("existing PR contains a non-canonical record path")
            return path.as_posix()
    raise RequestError("existing PR is missing its canonical record path metadata")


def build_pr_body(
    *,
    issue_number: int,
    request: dict[str, Any],
    payload_sha256: str,
    record_path: str,
) -> str:
    heading = "Content lifecycle request" if request["operation"] == "delete" else "Content write request"
    lines = [
        f"## {heading}",
        "",
        f"- Request ID: {request['request_id']}",
        f"- Payload SHA-256: {payload_sha256}",
        f"- Operation: {request['operation']}",
        f"- Record type: {request['type']}",
        f"- Record ID: {request_record_id(request)}",
        f"- Canonical path: {record_path}",
        f"- Expected base SHA: {request['expected_base_sha']}",
    ]
    if request.get("delete_mode"):
        lines.append(f"- Delete mode: {request['delete_mode']}")
    if request.get("approval", {}).get("approval_comment_id"):
        lines.append(f"- Physical deletion authorization comment: {request['approval']['approval_comment_id']}")
    if request.get("reason"):
        lines.append(f"- Reason: {request['reason']}")
    lines.extend(
        [
            "",
            (
                "The record lifecycle change was performed through the guarded canonical CLI and checked on a feature branch."
                if request["operation"] == "delete"
                else "The record was written through the guarded canonical CLI, schema-validated, and checked on a feature branch."
            ),
            "The canonical human-readable Issue preview is generated from this exact payload, reference-resolved, and read back before the branch is created.",
            "The PR workflow dispatches the canonical database and repository policy checks for this exact branch head.",
            "",
            f"Refs #{issue_number}",
            "",
            f"Content-Write-Request: {request['request_id']}",
            f"Payload-SHA256: {payload_sha256}",
            f"Expected-Base-SHA: {request['expected_base_sha']}",
        ]
    )
    return "\n".join(lines)


def dispatch_workflow_and_wait(
    workflow: str,
    repository: str,
    branch: str,
    expected_head: str,
    *,
    inputs: dict[str, str] | None = None,
) -> dict[str, Any]:
    started = datetime.now(timezone.utc)
    command = ["gh", "workflow", "run", workflow, "--repo", repository, "--ref", branch]
    for key, value in sorted((inputs or {}).items()):
        command.extend(["--field", f"{key}={value}"])
    run_command(command)
    deadline = time.monotonic() + 1800
    run_info: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        runs = gh_json(
            [
                "run",
                "list",
                "--repo",
                repository,
                "--workflow",
                workflow,
                "--branch",
                branch,
                "--event",
                "workflow_dispatch",
                "--limit",
                "10",
                "--json",
                "databaseId,headSha,status,conclusion,createdAt",
            ]
        )
        if isinstance(runs, list):
            candidates = []
            for item in runs:
                if item.get("headSha") != expected_head:
                    continue
                try:
                    created_at = datetime.fromisoformat(str(item.get("createdAt", "")).replace("Z", "+00:00"))
                except ValueError:
                    continue
                if created_at >= started:
                    candidates.append(item)
            if candidates:
                run_info = candidates[0]
                break
        time.sleep(3)
    if not run_info:
        raise ValidationFailure(f"workflow dispatch did not create a run for {workflow} at {expected_head}")
    run_id = str(run_info["databaseId"])
    try:
        run_command(["gh", "run", "watch", run_id, "--repo", repository, "--exit-status"], timeout=1800)
    except subprocess.CalledProcessError as error:
        details = (error.stdout or "") + "\n" + (error.stderr or "")
        raise ValidationFailure(f"{workflow} run {run_id} failed: {details[-3000:]}") from error
    final = gh_json(
        [
            "run",
            "view",
            run_id,
            "--repo",
            repository,
            "--json",
            "databaseId,headSha,status,conclusion",
        ]
    )
    if not isinstance(final, dict) or final.get("conclusion") != "success":
        raise ValidationFailure(f"{workflow} run {run_id} did not conclude successfully")
    return {"workflow": workflow, "run_id": int(run_id), "head_sha": final.get("headSha"), "conclusion": final.get("conclusion")}


def run_required_checks(
    repository: str,
    branch: str,
    expected_base_sha: str,
    pr_number: int | None = None,
) -> tuple[list[dict[str, Any]], str]:
    canonical_runs: list[dict[str, Any]] = []
    for attempt in range(2):
        head_before = get_remote_sha(f"refs/heads/{branch}")
        if not head_before:
            raise RequestError("request branch disappeared before CI dispatch")
        run = dispatch_workflow_and_wait(WORKFLOWS[0], repository, branch, head_before)
        canonical_runs.append(run)
        head_after = get_remote_sha(f"refs/heads/{branch}")
        if not head_after:
            raise RequestError("request branch disappeared after canonical validation")
        if head_after == head_before:
            break
        if attempt == 1:
            raise ValidationFailure("canonical report generation kept changing the request branch")
    final_head = get_remote_sha(f"refs/heads/{branch}")
    if not final_head:
        raise RequestError("request branch disappeared before policy validation")
    fetch_remote_branch(branch)
    run_command(["git", "switch", "--detach", f"origin/{branch}"])
    validate_commit_history(expected_base_sha, "HEAD")
    policy_inputs = {}
    if pr_number is not None:
        policy_inputs = {
            "pull_request_number": str(pr_number),
            "expected_head_sha": final_head,
            "base_sha": expected_base_sha,
        }
    policy_run = dispatch_workflow_and_wait(
        WORKFLOWS[1],
        repository,
        branch,
        final_head,
        inputs=policy_inputs,
    )
    if get_remote_sha(f"refs/heads/{branch}") != final_head:
        raise ValidationFailure("request branch changed during policy validation")
    preview_run = dispatch_workflow_and_wait(
        WORKFLOWS[2],
        repository,
        branch,
        final_head,
        inputs={"base_sha": expected_base_sha},
    )
    if get_remote_sha(f"refs/heads/{branch}") != final_head:
        raise ValidationFailure("request branch changed during minimal preview validation")
    return canonical_runs + [policy_run, preview_run], final_head


def get_pull_request_state(repository: str, pr_number: int) -> dict[str, Any]:
    value = gh_json(
        [
            "pr",
            "view",
            str(pr_number),
            "--repo",
            repository,
            "--json",
            "state,headRefOid,mergedAt,mergeCommit,url,number,mergeStateStatus,reviewDecision,autoMergeRequest",
        ]
    )
    if not isinstance(value, dict):
        raise ValidationFailure("GitHub did not return pull request merge state")
    return value


def verify_merge_on_main(merge_commit_sha: str) -> str:
    run_command(["git", "fetch", "origin", "main"])
    main_sha = get_main_sha()
    result = run_command(
        ["git", "merge-base", "--is-ancestor", merge_commit_sha, "origin/main"],
        check=False,
    )
    if result.returncode != 0:
        raise ValidationFailure("GitHub reports a merged PR but its merge commit is not reachable from main")
    return main_sha


def request_auto_merge_and_wait(
    repository: str,
    pr_number: int,
    expected_head_sha: str,
    *,
    timeout_seconds: int = 1800,
) -> dict[str, Any]:
    current = get_pull_request_state(repository, pr_number)
    state = str(current.get("state", "")).upper()
    if state == "MERGED":
        merge_commit = current.get("mergeCommit") or {}
        merge_sha = merge_commit.get("oid")
        if not merge_sha:
            raise ValidationFailure("merged pull request is missing its merge commit SHA")
        main_sha = verify_merge_on_main(merge_sha)
        return {"status": "MERGED", "merge_commit_sha": merge_sha, "head_sha": expected_head_sha, "main_sha": main_sha}
    if state != "OPEN":
        raise RequestError("pull request is no longer open and was not merged")
    if current.get("headRefOid") != expected_head_sha:
        raise RequestError("pull request head changed before auto-merge could be enabled")

    # GitHub remains the merge authority: never use --admin or bypass required checks.
    run_command(
        [
            "gh",
            "pr",
            "merge",
            str(pr_number),
            "--repo",
            repository,
            "--auto",
            "--squash",
        ]
    )

    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        current = get_pull_request_state(repository, pr_number)
        state = str(current.get("state", "")).upper()
        if state == "MERGED":
            if current.get("headRefOid") and current.get("headRefOid") != expected_head_sha:
                raise ValidationFailure("pull request head changed while GitHub was merging it")
            merge_commit = current.get("mergeCommit") or {}
            merge_sha = merge_commit.get("oid")
            if not merge_sha:
                raise ValidationFailure("merged pull request is missing its merge commit SHA")
            main_sha = verify_merge_on_main(merge_sha)
            return {"status": "MERGED", "merge_commit_sha": merge_sha, "head_sha": expected_head_sha, "main_sha": main_sha}
        if state != "OPEN":
            raise RequestError("pull request closed before auto-merge completed")
        if current.get("headRefOid") != expected_head_sha:
            raise ValidationFailure("pull request head changed while auto-merge was pending")
        time.sleep(5)

    review_decision = current.get("reviewDecision")
    merge_state = current.get("mergeStateStatus")
    human_review_required = review_decision in {"REVIEW_REQUIRED", "CHANGES_REQUESTED"}
    message = (
        "GitHub auto-merge is waiting for a required human review."
        if human_review_required
        else "GitHub auto-merge was enabled; required checks or merge-queue processing remain pending."
    )
    return {
        "status": "MERGE_PENDING",
        "head_sha": expected_head_sha,
        "merge_state": merge_state,
        "review_decision": review_decision,
        "auto_merge_enabled": bool(current.get("autoMergeRequest")),
        "message": message,
    }


def close_tracking_issue(repository: str, issue_number: int) -> None:
    last_error = ""
    for attempt in range(3):
        result = run_command(
            [
                "gh",
                "issue",
                "close",
                str(issue_number),
                "--repo",
                repository,
                "--reason",
                "completed",
            ],
            check=False,
        )
        if result.returncode == 0:
            return
        last_error = ((result.stdout or "") + "\n" + (result.stderr or "")).strip()
        if "already closed" in last_error.lower():
            return
        if attempt < 2:
            time.sleep(2)
    raise ValidationFailure(f"merged request Issue could not be closed: {last_error[-1000:]}")

def record_terminal_success(repository: str, issue_number: int, result: dict[str, Any]) -> None:
    if result.get("status") != "MERGED" or not result.get("merge_commit_sha") or not result.get("main_sha"):
        raise ValidationFailure("terminal success requires verified merge and main SHAs")
    post_result(repository, issue_number, result)
    set_issue_status(repository, issue_number, "merged")
    close_tracking_issue(repository, issue_number)


def create_or_resume_request(
    repository: str,
    issue_number: int,
    request: dict[str, Any],
    payload_sha256: str,
    branch: str,
    existing_pr: dict[str, Any] | None,
    branch_exists: bool,
) -> tuple[dict[str, Any], str]:
    expected_base = request["expected_base_sha"]
    subject = commit_subject(request)
    record_path = ""

    if existing_pr:
        metadata = parse_metadata(str(existing_pr.get("body", "")))
        if not metadata_matches(metadata, request["request_id"], payload_sha256, expected_base):
            raise RequestError("a pull request already exists for this branch with different request metadata")
        state = str(existing_pr.get("state", "")).upper()
        if state == "MERGED":
            return existing_pr, ""
        if state != "OPEN":
            raise RequestError("a closed pull request already exists for this request")
        if not branch_exists:
            raise RequestError("an open pull request exists but its head branch ref is missing")
        fetch_remote_branch(branch)
        remote_head = get_remote_sha(f"refs/heads/{branch}")
        if existing_pr.get("headRefOid") and remote_head != existing_pr.get("headRefOid"):
            raise RequestError("pull request head does not match its remote branch ref")
        merge_base = run_command(["git", "merge-base", expected_base, f"origin/{branch}"]).stdout.strip()
        if merge_base != expected_base:
            raise RequestError("existing request PR branch is not based on its expected main SHA")
        verify_request_metadata_in_history(
            branch,
            expected_base,
            request["request_id"],
            payload_sha256,
        )
        paths = run_command(["git", "diff", "--name-only", f"{expected_base}..origin/{branch}"]).stdout.splitlines()
        record_path = record_path_from_pr_body(str(existing_pr.get("body", "")))
        if record_path not in paths:
            raise RequestError("existing request PR no longer contains its requested canonical record")
        run_command(["git", "switch", "--detach", f"origin/{branch}"])
        validate_worktree(branch, str(existing_pr.get("body", "")), subject, expected_base)
        return existing_pr, record_path

    if branch_exists:
        verify_resumable_branch(branch, expected_base, request["request_id"], payload_sha256)
        fetch_remote_branch(branch)
        paths = run_command(["git", "diff", "--name-only", f"{expected_base}..origin/{branch}"]).stdout.splitlines()
        record_path = paths[0]
        run_command(["git", "switch", "--detach", f"origin/{branch}"])
        pr_body = build_pr_body(
            issue_number=issue_number,
            request=request,
            payload_sha256=payload_sha256,
            record_path=record_path,
        )
        validate_worktree(branch, pr_body, subject, expected_base)
    else:
        run_command(["git", "fetch", "origin", "main"])
        if get_main_sha() != expected_base:
            raise RequestError("main changed before the request branch could be created")
        run_command(["git", "switch", "--create", branch, expected_base])
        record_path = run_content_cli(request)
        pr_body = build_pr_body(
            issue_number=issue_number,
            request=request,
            payload_sha256=payload_sha256,
            record_path=record_path,
        )
        status_lines = run_command(["git", "status", "--porcelain", "--untracked-files=all"]).stdout.splitlines()
        changed_paths = [line[3:] for line in status_lines if len(line) >= 4]
        if changed_paths != [record_path]:
            raise ValidationFailure(f"write changed unexpected worktree paths: {changed_paths}")
        run_command(["git", "add", "--", record_path])
        staged_paths = run_command(["git", "diff", "--cached", "--name-only"]).stdout.splitlines()
        if staged_paths != [record_path]:
            raise ValidationFailure(f"staged paths are not limited to the requested record: {staged_paths}")
        run_command(["git", "diff", "--cached", "--check"])
        validate_worktree(branch, pr_body, subject)
        metadata = commit_metadata(request, payload_sha256)
        run_command(["git", "commit", "-m", subject, "-m", metadata])
        validate_commit_history(expected_base, "HEAD")
        changed = run_command(["git", "diff", "--name-only", f"{expected_base}..HEAD"]).stdout.splitlines()
        if changed != [record_path]:
            raise ValidationFailure(f"request commit changed unexpected paths: {changed}")
        if get_main_sha() != expected_base:
            raise RequestError("main advanced during validation; refusing to push a stale request branch")
        run_command(["git", "push", "origin", branch])
        if get_main_sha() != expected_base:
            raise RequestError("main advanced after branch push; refusing to create a stale pull request")

    pr_body = build_pr_body(
        issue_number=issue_number,
        request=request,
        payload_sha256=payload_sha256,
        record_path=record_path,
    )
    env = os.environ.copy()
    env["GITHUB_HEAD_REF"] = branch
    env["GITHUB_PR_BODY"] = pr_body
    env["GITHUB_REPOSITORY"] = repository
    env["GITHUB_TOKEN"] = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN", "")
    run_command(["python3", "scripts/check_branch_name.py", "--check-issue"], env=env)
    if get_main_sha() != expected_base:
        raise RequestError("main advanced before pull request creation")
    try:
        run_command(
            [
                "gh",
                "pr",
                "create",
                "--repo",
                repository,
                "--base",
                "main",
                "--head",
                branch,
                "--title",
                subject,
                "--body",
                pr_body,
            ]
        )
    except subprocess.CalledProcessError:
        recovered = get_existing_pr(repository, branch)
        if not recovered:
            raise
        recovered_metadata = parse_metadata(str(recovered.get("body", "")))
        if not metadata_matches(recovered_metadata, request["request_id"], payload_sha256, expected_base):
            raise RequestError("PR creation failed and the existing PR does not match this request")
        return recovered, record_path
    created = get_existing_pr(repository, branch)
    if not created:
        raise RequestError("GitHub did not return the newly created pull request")
    return created, record_path


def main() -> int:
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if not event_path:
        print("GITHUB_EVENT_PATH is not available")
        return 1
    event = json.loads(Path(event_path).read_text(encoding="utf-8"))
    if not authorized_issue_comment(event):
        print("Ignoring non-owner, closed-issue, PR, or non-content-write comment")
        return 0

    repository = str(event["repository"]["full_name"])
    issue_number = int(event["issue"]["number"])
    comment = event["comment"]
    comment_id = str(comment.get("id", "unknown"))
    comment_body = str(comment.get("body", ""))
    approval_comment = comment_body.startswith("content-delete-approval:v1")
    try:
        if approval_comment:
            approval_lines = comment_body.splitlines()
            if len(approval_lines) < 2:
                raise RequestError("physical-delete approval JSON is missing")
            approval_data = json.loads("\n".join(approval_lines[1:]))
            approval_schema_path = ROOT / "schemas" / "phdnews" / "content-delete-approval-v1.schema.json"
            approval_validator = Draft202012Validator(load_request_schema(approval_schema_path))
            approval_errors = list(approval_validator.iter_errors(approval_data))
            if approval_errors:
                raise RequestError("invalid physical-delete approval: " + approval_errors[0].message)
            prior_comments = get_issue_comments(repository, issue_number)
            owner_id = str((event.get("repository") or {}).get("owner", {}).get("id", ""))
            matches = []
            for prior in prior_comments:
                if str((prior.get("user") or {}).get("id", "")) != owner_id:
                    continue
                if str(prior.get("body", "")).startswith("content-delete:v1"):
                    candidate = parse_request_comment(str(prior.get("body", "")))
                    candidate_sha = canonical_payload_sha256(candidate)
                    if candidate.get("request_id") == approval_data["request_id"]:
                        matches.append((candidate, candidate_sha))
            if not matches:
                raise RequestError("no matching owner-authored content-delete:v1 request exists on this Issue")
            if len({item[1] for item in matches}) != 1:
                raise RequestError("request_id has conflicting owner-authored delete payloads")
            request, payload_sha256 = matches[-1]
            if (
                payload_sha256 != approval_data["payload_sha256"]
                or request["expected_base_sha"] != approval_data["expected_base_sha"]
                or request.get("delete_mode") != "physical"
            ):
                raise RequestError("physical-delete approval does not match the exact request payload and base SHA")
            request["approval"] = {
                "approval_comment_id": str(comment_id),
                "approved_by_id": str((comment.get("user") or {}).get("id", "")),
                "confirm_physical_delete": approval_data["confirm_physical_delete"],
            }
        else:
            request = parse_request_comment(comment_body)
            payload_sha256 = canonical_payload_sha256(request)
    except (RequestError, json.JSONDecodeError) as error:
        post_result(
            repository,
            issue_number,
            {
                "request_id": f"invalid-comment-{comment_id}",
                "payload_sha256": None,
                "status": "REJECTED",
                "issue_number": issue_number,
                "message": str(error),
            },
        )
        return 0

    request_id = request["request_id"]
    request["payload_sha256"] = payload_sha256
    set_issue_classification(repository, issue_number, request)
    if request.get("operation") == "delete" and request.get("delete_mode") == "physical" and not approval_comment:
        set_issue_status(repository, issue_number, "blocked")
        post_result(repository, issue_number, {
            "request_id": request_id,
            "payload_sha256": payload_sha256,
            "status": "APPROVAL_REQUIRED",
            "issue_number": issue_number,
            "expected_base_sha": request["expected_base_sha"],
            "message": "Physical deletion requires a separate owner-authored content-delete-approval:v1 comment bound to this exact request_id, payload SHA-256, and expected base SHA.",
        })
        return 0
    set_issue_status(repository, issue_number, "processing")
    branch = build_branch_name(issue_number, request_id)
    expected_base = request["expected_base_sha"]
    try:
        comments = get_issue_comments(repository, issue_number)
        prior_result = find_prior_result(comments, request_id)
        existing_pr = get_existing_pr(repository, branch)
        remote_sha = get_remote_sha(f"refs/heads/{branch}")
        branch_exists = remote_sha is not None
        branch_metadata = get_branch_metadata(branch) if branch_exists and not existing_pr else None
        pr_metadata = parse_metadata(str(existing_pr.get("body", ""))) if existing_pr else None
    except Exception as error:
        post_result(
            repository,
            issue_number,
            {
                "request_id": request_id,
                "payload_sha256": payload_sha256,
                "status": "ERROR",
                "issue_number": issue_number,
                "branch": branch,
                "message": f"could not inspect GitHub request state: {error}"[:1000],
            },
        )
        return 0

    decision = idempotency_decision(
        request_id=request_id,
        payload_sha256=payload_sha256,
        expected_base_sha=expected_base,
        prior_result=prior_result,
        existing_pr_metadata=pr_metadata,
        existing_branch_metadata=branch_metadata,
    )
    if decision == "done":
        if prior_result and prior_result.get("status") == "MERGED":
            set_issue_status(repository, issue_number, "merged")
            close_tracking_issue(repository, issue_number)
        print(f"Request {request_id} already has a terminal result")
        return 0
    if decision == "conflict":
        set_issue_status(repository, issue_number, "blocked")
        post_result(
            repository,
            issue_number,
            {
                "request_id": request_id,
                "payload_sha256": payload_sha256,
                "status": "CONFLICT",
                "issue_number": issue_number,
                "branch": branch,
                "message": "request_id was reused with different payload or conflicting branch/PR metadata",
            },
        )
        return 0

    if existing_pr and str(existing_pr.get("state", "")).upper() == "MERGED":
        merged_state = get_pull_request_state(repository, int(existing_pr["number"]))
        merge_commit = merged_state.get("mergeCommit") or {}
        merge_sha = merge_commit.get("oid")
        if not merge_sha:
            raise ValidationFailure("merged pull request is missing its merge commit SHA")
        main_sha = verify_merge_on_main(merge_sha)
        record_terminal_success(
            repository,
            issue_number,
            {
                "request_id": request_id,
                "payload_sha256": payload_sha256,
                "status": "MERGED",
                "issue_number": issue_number,
                "branch": branch,
                "pr_number": existing_pr.get("number"),
                "pr_url": existing_pr.get("url"),
                "merge_commit_sha": merge_sha,
                "main_sha": main_sha,
                "message": "the idempotent request is merged and verified on main",
            },
        )
        return 0

    try:
        observed_main = get_main_sha()
    except Exception as error:
        post_result(
            repository,
            issue_number,
            {
                "request_id": request_id,
                "payload_sha256": payload_sha256,
                "status": "ERROR",
                "issue_number": issue_number,
                "branch": branch,
                "message": f"could not resolve current main SHA: {error}"[:1000],
            },
        )
        return 0
    if observed_main != expected_base:
        set_issue_status(repository, issue_number, "blocked")
        post_result(
            repository,
            issue_number,
            {
                "request_id": request_id,
                "payload_sha256": payload_sha256,
                "status": "STALE_BASE",
                "issue_number": issue_number,
                "branch": branch,
                "expected_base_sha": expected_base,
                "observed_main_sha": observed_main,
                "message": "main no longer matches expected_base_sha; submit a new request_id against the current main SHA",
            },
        )
        return 0

    try:
        validate_request_target_type(request)
        if request.get("operation") == "delete" and request.get("delete_mode") == "physical":
            from scripts import phdnews_content_writes as content_writes
            records, dataset_errors = content_module.load_dataset()
            if dataset_errors:
                raise RequestError("canonical dataset cannot be safely indexed for deletion: " + "; ".join(dataset_errors[:20]))
            inbound = content_writes.find_inbound_references(content_module, request["id"], records)
            if inbound:
                details = "; ".join(f"{item['source_id']} ({item['field']})" for item in inbound[:20])
                set_issue_status(repository, issue_number, "blocked")
                post_result(repository, issue_number, {
                    "request_id": request_id,
                    "payload_sha256": payload_sha256,
                    "status": "BLOCKED_REFERENCES",
                    "issue_number": issue_number,
                    "message": "Physical deletion is blocked by inbound references: " + details,
                })
                return 0
    except RequestError as error:
        set_issue_status(repository, issue_number, "validation-failed")
        post_result(
            repository,
            issue_number,
            {
                "request_id": request_id,
                "payload_sha256": payload_sha256,
                "status": "REJECTED",
                "issue_number": issue_number,
                "branch": branch,
                "expected_base_sha": expected_base,
                "message": str(error)[:1000],
            },
        )
        return 0

    try:
        records, dataset_errors = content_module.load_dataset()
        if dataset_errors:
            raise content_preview.PreviewError(
                "The canonical database cannot resolve preview references: "
                + "; ".join(dataset_errors[:10])
            )
        publish_request_preview(
            repository,
            issue_number,
            str((event.get("issue") or {}).get("body") or ""),
            request,
            records,
        )
    except content_preview.PreviewError as error:
        set_issue_status(repository, issue_number, "validation-failed")
        post_result(
            repository,
            issue_number,
            {
                "request_id": request_id,
                "payload_sha256": payload_sha256,
                "status": "VALIDATION_FAILED",
                "issue_number": issue_number,
                "branch": branch,
                "expected_base_sha": expected_base,
                "message": str(error)[:1000],
            },
        )
        return 0
    except Exception as error:
        set_issue_status(repository, issue_number, "blocked")
        post_result(
            repository,
            issue_number,
            {
                "request_id": request_id,
                "payload_sha256": payload_sha256,
                "status": "ERROR",
                "issue_number": issue_number,
                "branch": branch,
                "expected_base_sha": expected_base,
                "message": f"could not publish/read back the canonical Issue preview: {error}"[:1000],
            },
        )
        return 0
    attempt = int((prior_result or {}).get("attempt", 0)) + 1
    try:
        pr, record_path = create_or_resume_request(
            repository,
            issue_number,
            request,
            payload_sha256,
            branch,
            existing_pr,
            branch_exists,
        )
        if get_main_sha() != expected_base:
            raise RequestError("main advanced after pull request creation")
        if str(pr.get("state", "")).upper() == "MERGED":
            merged_state = get_pull_request_state(repository, int(pr["number"]))
            merge_commit = merged_state.get("mergeCommit") or {}
            merge_sha = merge_commit.get("oid")
            if not merge_sha:
                raise ValidationFailure("merged pull request is missing its merge commit SHA")
            main_sha = verify_merge_on_main(merge_sha)
            record_terminal_success(
                repository,
                issue_number,
                {
                    "request_id": request_id,
                    "payload_sha256": payload_sha256,
                    "status": "MERGED",
                    "issue_number": issue_number,
                    "branch": branch,
                    "pr_number": pr.get("number"),
                    "pr_url": pr.get("url"),
                    "merge_commit_sha": merge_sha,
                    "main_sha": main_sha,
                    "attempt": attempt,
                    "message": "the idempotent request is merged and verified on main",
                },
            )
            return 0

        checks, final_head = run_required_checks(
            repository,
            branch,
            expected_base,
            int(pr["number"]),
        )
        set_issue_status(repository, issue_number, "ready")
        if get_main_sha() != expected_base:
            raise RequestError("main advanced while pull request checks were running")
        merge_result = request_auto_merge_and_wait(
            repository,
            int(pr["number"]),
            final_head,
        )
        result = {
            "request_id": request_id,
            "payload_sha256": payload_sha256,
            "status": merge_result["status"],
            "issue_number": issue_number,
            "branch": branch,
            "record_path": record_path,
            "record_id": request_record_id(request),
            "pr_number": pr.get("number"),
            "pr_url": pr.get("url"),
            "expected_base_sha": expected_base,
            "head_sha": final_head,
            "checks": checks,
            "attempt": attempt,
            "message": (
                "pull request merged after GitHub required checks passed"
                if merge_result["status"] == "MERGED"
                else merge_result["message"]
            ),
        }
        if merge_result.get("merge_commit_sha"):
            result["merge_commit_sha"] = merge_result["merge_commit_sha"]
        if merge_result.get("main_sha"):
            result["main_sha"] = merge_result["main_sha"]
        if merge_result["status"] == "MERGED":
            record_terminal_success(repository, issue_number, result)
        else:
            post_result(repository, issue_number, result)
            review_blocked = merge_result.get("review_decision") in {"REVIEW_REQUIRED", "CHANGES_REQUESTED"}
            set_issue_status(repository, issue_number, "blocked" if review_blocked else "ready")
        return 0
    except RequestError as error:
        message = str(error).lower()
        if "main" in message and ("changed" in message or "advanced" in message or "stale" in message):
            status = "STALE_BASE"
        elif "branch" in message or "metadata" in message or "pull request already exists" in message:
            status = "CONFLICT"
        else:
            status = "REJECTED"
        try:
            latest_main = get_main_sha()
        except Exception:
            latest_main = None
        set_issue_status(
            repository,
            issue_number,
            "blocked" if status in {"STALE_BASE", "CONFLICT"} else "validation-failed",
        )
        post_result(
            repository,
            issue_number,
            {
                "request_id": request_id,
                "payload_sha256": payload_sha256,
                "status": status,
                "issue_number": issue_number,
                "branch": branch,
                "expected_base_sha": expected_base,
                "observed_main_sha": latest_main,
                "attempt": attempt,
                "message": str(error)[:1000],
            },
        )
        return 0
    except (ValidationFailure, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        set_issue_status(
            repository,
            issue_number,
            "validation-failed" if isinstance(error, ValidationFailure) else "blocked",
        )
        details = str(error)
        if isinstance(error, subprocess.CalledProcessError):
            details = ((error.stdout or "") + "\n" + (error.stderr or ""))[-3000:] or str(error)
        post_result(
            repository,
            issue_number,
            {
                "request_id": request_id,
                "payload_sha256": payload_sha256,
                "status": "VALIDATION_FAILED" if isinstance(error, ValidationFailure) else "ERROR",
                "issue_number": issue_number,
                "branch": branch,
                "expected_base_sha": expected_base,
                "attempt": attempt,
                "message": details[:3000],
            },
        )
        return 0
    except Exception as error:
        set_issue_status(repository, issue_number, "blocked")
        post_result(
            repository,
            issue_number,
            {
                "request_id": request_id,
                "payload_sha256": payload_sha256,
                "status": "ERROR",
                "issue_number": issue_number,
                "branch": branch,
                "expected_base_sha": expected_base,
                "attempt": attempt,
                "message": f"unexpected {type(error).__name__}: {error}"[:1000],
            },
        )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
