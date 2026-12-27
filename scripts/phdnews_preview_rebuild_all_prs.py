#!/usr/bin/env python3
"""Reconstruct every open same-repository PR preview from GitHub source of truth."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

try:
    from scripts.phdnews_preview_composite import add_pr, inventory_matches, tree_digest
    from scripts.phdnews_preview_pr_snapshot import prepare_snapshot
except ModuleNotFoundError:
    from phdnews_preview_composite import add_pr, inventory_matches, tree_digest
    from phdnews_preview_pr_snapshot import prepare_snapshot


API = "https://api.github.com"
SHA = re.compile(r"^[0-9a-f]{40}$")


class RebuildError(RuntimeError):
    pass


def api_json(url: str, token: str):
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except (OSError, ValueError, urllib.error.URLError) as exc:
        raise RebuildError(f"GitHub API read failed for {url}: {exc}") from exc


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def renderer_version(repo: Path) -> str:
    source = (repo / "scripts/phdnews_preview.py").read_text(encoding="utf-8")
    match = re.search(r'^VERSION = "([^"]+)"', source, re.MULTILINE)
    if not match:
        raise RebuildError("trusted renderer version could not be determined")
    return match.group(1)


def open_same_repository_prs(repository: str, token: str) -> list[dict]:
    owner, name = repository.split("/", 1)
    result = []
    for page in range(1, 21):
        url = f"{API}/repos/{owner}/{name}/pulls?state=open&per_page=100&page={page}"
        items = api_json(url, token)
        if not isinstance(items, list):
            raise RebuildError("GitHub open PR inventory is malformed")
        for pr in items:
            head_repo = (pr.get("head") or {}).get("repo") or {}
            base = pr.get("base") or {}
            head = pr.get("head") or {}
            if (
                head_repo.get("full_name") != repository
                or base.get("ref") != "main"
            ):
                continue
            number = pr.get("number")
            head_sha = head.get("sha")
            base_sha = base.get("sha")
            if type(number) is not int or number <= 0 or not SHA.fullmatch(str(head_sha)) or not SHA.fullmatch(str(base_sha)):
                raise RebuildError("eligible PR has incomplete identity or SHA")
            result.append({"number": number, "head_sha": head_sha, "base_sha": base_sha})
        if len(items) < 100:
            break
    else:
        raise RebuildError("open PR inventory exceeded the bounded 2,000-item safety limit")
    return sorted(result, key=lambda item: item["number"])


def preview_report_metrics(render_path: Path, recovery_path: Path, pr_number: int) -> dict:
    """Load optional preview metrics without hiding malformed non-empty evidence."""
    if type(pr_number) is not int or pr_number <= 0:
        raise RebuildError("PR number must be a positive integer")

    if render_path.is_file() and render_path.stat().st_size > 0:
        result = json.loads(render_path.read_text(encoding="utf-8"))
        if not isinstance(result, dict):
            raise RebuildError("PR render report must contain a JSON object")
        return result

    if recovery_path.is_file() and recovery_path.stat().st_size > 0:
        recovery = json.loads(recovery_path.read_text(encoding="utf-8"))
        if not isinstance(recovery, dict):
            raise RebuildError("PR recovery report must contain a JSON object")
        rebuilt_prs = recovery.get("rebuilt_prs", [])
        if not isinstance(rebuilt_prs, list):
            raise RebuildError("PR recovery report rebuilt_prs must be an array")
        current = next(
            (
                item for item in rebuilt_prs
                if isinstance(item, dict) and item.get("number") == pr_number
            ),
            {},
        )
        metrics = current.get("render_metrics") or {}
        if not isinstance(metrics, dict):
            raise RebuildError("PR recovery render_metrics must contain a JSON object")
        return metrics

    # Empty files are created by tee even when an earlier guarded step fails
    # before emitting JSON. Treat them as unavailable metrics; the earlier
    # build/recovery step remains failed and the workflow still fails closed.
    return {}


def rebuild_all(repository: str, token: str, repo: Path, base_sha: str, site: Path, temp_root: Path) -> dict:
    repo = repo.resolve()
    site = site.resolve()
    temp_root = temp_root.resolve()
    actual_base = git(repo, "rev-parse", "HEAD")
    if actual_base != base_sha:
        raise RebuildError(f"trusted checkout is not the expected base: {actual_base} != {base_sha}")
    version = renderer_version(repo)
    prs = open_same_repository_prs(repository, token)
    built = []
    temp_root.mkdir(parents=True, exist_ok=True)

    for pr in prs:
        number = pr["number"]
        head_sha = pr["head_sha"]
        pr_base_sha = pr["base_sha"]
        if pr_base_sha != base_sha:
            raise RebuildError(f"PR #{number} base moved during composite reconstruction")
        workspace = temp_root / f"source-{number}"
        output = temp_root / f"mdp-pr-{number}"
        try:
            git(repo, "fetch", "--no-tags", "origin", f"refs/pull/{number}/head")
            fetched = git(repo, "rev-parse", "FETCH_HEAD")
            if fetched != head_sha:
                raise RebuildError(f"PR #{number} head moved during reconstruction: {head_sha} != {fetched}")
            snapshot = prepare_snapshot(repo, head_sha, base_sha, str(number), workspace)
            env = {
                **os.environ,
                "PREVIEW_OUTPUT_DIR": str(output),
                "PREVIEW_SOURCE_SHA": snapshot["render_tree_sha"],
                "PREVIEW_BASE_SHA": base_sha,
            }
            started = time.perf_counter()
            render = subprocess.run(
                ["make", "preview-build"],
                cwd=workspace,
                env=env,
                check=True,
                capture_output=True,
                text=True,
            )
            duration_ms = round((time.perf_counter() - started) * 1000)
            if render.stdout:
                print(render.stdout, end="")
            if render.stderr:
                print(render.stderr, file=sys.stderr, end="")
            render_metrics = {}
            try:
                render_metrics = json.loads(render.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                pass
            subprocess.run(
                [sys.executable, str(workspace / "scripts/audit_phdnews_preview.py"), str(output)],
                cwd=workspace,
                env=env,
                check=True,
            )
            digest = add_pr(site, output, str(number), head_sha, base_sha, version)
            built.append({
                "number": number,
                "head_sha": head_sha,
                "base_sha": base_sha,
                "tree_sha256": digest,
                "render_tree_sha": snapshot["render_tree_sha"],
                "render_duration_ms": duration_ms,
                "render_metrics": render_metrics,
            })
        except Exception as exc:
            raise RebuildError(f"failed to reconstruct PR #{number}; refusing partial Pages artifact: {exc}") from exc
        finally:
            subprocess.run(
                ["git", "-C", str(repo), "worktree", "remove", "--force", str(workspace)],
                check=False,
                capture_output=True,
            )
    return {
        "base_sha": base_sha,
        "renderer_version": version,
        "rebuilt_prs": built,
        "active_pr_numbers": [item["number"] for item in prs],
        "composite_tree_sha256": tree_digest(site),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--token", default=os.environ.get("GH_TOKEN", ""))
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--base-sha", required=True)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--temp-root", type=Path, required=True)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--ignore-pr-number", action="append", default=[])
    args = parser.parse_args()
    try:
        if not args.token:
            raise RebuildError("GH_TOKEN is required to enumerate open PRs")
        if args.check_only:
            prs = open_same_repository_prs(args.repository, args.token)
            try:
                matches = inventory_matches(
                    args.site,
                    prs,
                    renderer_version(args.repo_root),
                    ignore_numbers=set(args.ignore_pr_number),
                )
            except (OSError, ValueError):
                # An incomplete/corrupt previous inventory is recoverable: rebuild it
                # from the live GitHub PR inventory rather than trusting stale paths.
                matches = False
            print(json.dumps({
                "matches": matches,
                "active_pr_numbers": [item["number"] for item in prs],
            }, ensure_ascii=False, sort_keys=True))
            return 0
        result = rebuild_all(
            args.repository,
            args.token,
            args.repo_root,
            args.base_sha,
            args.site,
            args.temp_root,
        )
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except (RebuildError, OSError, subprocess.CalledProcessError, ValueError) as exc:
        print(f"PR preview reconstruction error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
