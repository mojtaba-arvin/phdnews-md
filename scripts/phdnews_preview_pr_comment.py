#!/usr/bin/env python3
"""Create or update one stable PR comment containing the database preview link."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request


API = "https://api.github.com"
MARKER = "<!-- phdnews-md-preview -->"
SHA = re.compile(r"^[0-9a-f]{40}$")
VERSION = re.compile(r"^[A-Za-z0-9._+-]{1,64}$")


class CommentError(ValueError):
    pass


def api_json(method: str, url: str, token: str, payload: dict | None = None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except (OSError, ValueError, urllib.error.URLError) as exc:
        raise CommentError(f"GitHub PR comment API {method} failed: {exc}") from exc


def render_body(repository: str, number: int, status: str, preview_url: str, head_sha: str, base_sha: str, renderer_version: str) -> str:
    if status == "ready":
        return "\n".join([
            MARKER,
            "### Database preview",
            f"- Repository: `{repository}`",
            f"- PR: #{number}",
            "- Deployment result: ready",
            f"[Open the PR preview]({preview_url})",
            "",
            f"- PR head: `{head_sha}`",
            f"- Base: `{base_sha}`",
            f"- Renderer: `{renderer_version}`",
            "- This preview is public and marked `noindex`; it is not access-controlled.",
        ])
    return "\n".join([
        MARKER,
        "### Database preview removed",
        "The PR was closed or merged and its preview path has been removed from the Pages deployment.",
        f"- Repository: `{repository}`",
        f"- PR: #{number}",
        "- Deployment result: removed",
        "",
        f"- Last PR head: `{head_sha}`",
        f"- Base: `{base_sha}`",
        f"- Renderer: `{renderer_version}`",
    ])


def update_preview_comment(
    repository: str,
    number: int,
    token: str,
    status: str,
    preview_url: str,
    head_sha: str,
    base_sha: str,
    renderer_version: str,
) -> dict:
    if "/" not in repository:
        raise CommentError("repository must be owner/name")
    if type(number) is not int or number <= 0:
        raise CommentError("invalid PR number")
    if status not in {"ready", "removed"}:
        raise CommentError("status must be ready or removed")
    if not SHA.fullmatch(head_sha) or not SHA.fullmatch(base_sha):
        raise CommentError("head and base must be full lowercase commit SHAs")
    if not VERSION.fullmatch(renderer_version):
        raise CommentError("invalid renderer version")
    if status == "ready":
        parsed = urllib.parse.urlparse(preview_url)
        owner, repository_name = repository.split("/", 1)
        expected_host = f"{owner.lower()}.github.io"
        expected_path = f"/{repository_name}/previews/pr-{number}/"
        if (
            parsed.scheme != "https"
            or parsed.hostname != expected_host
            or parsed.path != expected_path
            or parsed.query
            or parsed.fragment
        ):
            raise CommentError("preview URL is not the expected GitHub Pages PR path")
    else:
        preview_url = ""

    owner, name = repository.split("/", 1)
    comments = []
    for page in range(1, 21):
        url = f"{API}/repos/{owner}/{name}/issues/{number}/comments?per_page=100&page={page}"
        batch = api_json("GET", url, token)
        if not isinstance(batch, list):
            raise CommentError("PR comment inventory is malformed")
        comments.extend(batch)
        if len(batch) < 100:
            break
    else:
        raise CommentError("PR comment inventory exceeded the bounded 2,000-item safety limit")

    body = render_body(repository, number, status, preview_url, head_sha, base_sha, renderer_version)
    existing = next((item for item in reversed(comments) if MARKER in (item.get("body") or "")), None)
    if existing:
        return api_json(
            "PATCH",
            f"{API}/repos/{owner}/{name}/issues/comments/{existing['id']}",
            token,
            {"body": body},
        )
    return api_json(
        "POST",
        f"{API}/repos/{owner}/{name}/issues/{number}/comments",
        token,
        {"body": body},
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--number", type=int, required=True)
    parser.add_argument("--status", choices=("ready", "removed"), required=True)
    parser.add_argument("--preview-url", default="")
    parser.add_argument("--head-sha", required=True)
    parser.add_argument("--base-sha", required=True)
    parser.add_argument("--renderer-version", required=True)
    parser.add_argument("--token", default=os.environ.get("GH_TOKEN", ""))
    args = parser.parse_args()
    try:
        if not args.token:
            raise CommentError("GH_TOKEN is required to update the PR preview comment")
        result = update_preview_comment(
            args.repository,
            args.number,
            args.token,
            args.status,
            args.preview_url,
            args.head_sha,
            args.base_sha,
            args.renderer_version,
        )
        print(json.dumps({"comment_id": result.get("id"), "status": args.status}, sort_keys=True))
        return 0
    except (CommentError, OSError, ValueError, urllib.error.URLError) as exc:
        print(f"PR preview comment error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
