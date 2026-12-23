#!/usr/bin/env python3
"""Fail-closed validation of a PR title and every commit subject."""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

from check_commit_message import validate


def api_get(url: str, token: str):
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)




def load_pull_request_context(
    event: dict,
    repository: str,
    token: str,
    *,
    pr_number_env: str | None,
    expected_head_sha: str | None,
    expected_base_sha: str | None,
) -> dict[str, object]:
    if pr_number_env:
        try:
            number = int(pr_number_env)
        except ValueError as exc:
            raise ValueError("GITHUB_PR_NUMBER must be a positive integer") from exc
        if number <= 0:
            raise ValueError("GITHUB_PR_NUMBER must be a positive integer")
        pr = api_get(f"https://api.github.com/repos/{repository}/pulls/{number}", token)
    else:
        pr = event.get("pull_request") or {}
        number = pr.get("number")

    if type(number) is not int or pr.get("number") != number:
        raise ValueError("pull-request number is missing or inconsistent")
    title = pr.get("title")
    head = pr.get("head") or {}
    base = pr.get("base") or {}
    head_sha = head.get("sha")
    base_sha = base.get("sha")
    if not isinstance(title, str):
        raise ValueError("pull-request title is malformed")
    if pr_number_env and (not expected_head_sha or not expected_base_sha):
        raise ValueError("workflow-dispatched PR validation requires exact head and base SHAs")
    if (expected_head_sha or expected_base_sha) and (
        not isinstance(head_sha, str) or not isinstance(base_sha, str)
    ):
        raise ValueError("pull-request head or base SHA is malformed")
    if not isinstance(head_sha, str):
        head_sha = None
    if not isinstance(base_sha, str):
        base_sha = None
    if expected_head_sha and head_sha != expected_head_sha:
        raise ValueError("pull-request head SHA changed before commit validation")
    if expected_base_sha and base_sha != expected_base_sha:
        raise ValueError("pull-request base SHA changed before commit validation")
    if pr_number_env and pr.get("state") != "open":
        raise ValueError("workflow-dispatched PR is no longer open")
    return {
        "number": number,
        "title": title,
        "head_sha": head_sha,
        "base_sha": base_sha,
    }

def main() -> int:
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    repository = os.environ.get("GITHUB_REPOSITORY")
    token = os.environ.get("GITHUB_TOKEN")
    if not event_path or not repository or not token:
        print("Missing GitHub event, repository, or token context; failing closed.", file=sys.stderr)
        return 2
    try:
        with open(event_path, encoding="utf-8") as handle:
            event = json.load(handle)
        pr_context = load_pull_request_context(
            event,
            repository,
            token,
            pr_number_env=os.environ.get("GITHUB_PR_NUMBER"),
            expected_head_sha=os.environ.get("EXPECTED_HEAD_SHA"),
            expected_base_sha=os.environ.get("EXPECTED_BASE_SHA"),
        )
        number = pr_context["number"]
        title = pr_context["title"]
        failures = []
        for error in validate(title):
            failures.append(f"PR title: {error}")
        page = 1
        total = 0
        while True:
            query = urllib.parse.urlencode({"per_page": 100, "page": page})
            url = f"https://api.github.com/repos/{repository}/pulls/{number}/commits?{query}"
            commits = api_get(url, token)
            if not isinstance(commits, list):
                raise ValueError(f"commit page {page} is not a list")
            if not commits:
                break
            for item in commits:
                message = item.get("commit", {}).get("message")
                sha = item.get("sha", "UNKNOWN")
                if not isinstance(message, str) or not message:
                    raise ValueError(f"commit {sha} has no message")
                total += 1
                parents = item.get("parents", [])
                is_git_merge = message.splitlines()[0].startswith("Merge ") and isinstance(parents, list) and len(parents) >= 2
                for error in validate(message, allow_merge=is_git_merge):
                    failures.append(f"{sha}: {error}")
            if len(commits) < 100:
                break
            page += 1
            if page > 100:
                raise ValueError("pagination exceeded 100 pages; completeness cannot be proven")
        if total == 0:
            raise ValueError("GitHub returned no PR commits; completeness cannot be proven")
        final_context = load_pull_request_context(
            event,
            repository,
            token,
            pr_number_env=os.environ.get("GITHUB_PR_NUMBER"),
            expected_head_sha=os.environ.get("EXPECTED_HEAD_SHA"),
            expected_base_sha=os.environ.get("EXPECTED_BASE_SHA"),
        )
        if (
            final_context["head_sha"] != pr_context["head_sha"]
            or final_context["base_sha"] != pr_context["base_sha"]
        ):
            raise ValueError("pull-request head or base changed during commit validation")
        if failures:
            print("\n".join(failures), file=sys.stderr)
            return 1
        print(f"Validated PR title and all {total} commit subjects.")
        return 0
    except (OSError, ValueError, KeyError, TypeError, urllib.error.URLError) as exc:
        print(f"PR commit validation could not complete; failing closed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
