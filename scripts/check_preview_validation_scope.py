#!/usr/bin/env python3
"""Fail-closed classifier for the minimal preview validation check scope."""
from __future__ import annotations

import argparse
import fnmatch
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterable


SHA_RE = re.compile(r"^[0-9a-f]{40}$")

EXACT_PATHS = frozenset(
    {
        ".github/workflows/database-preview-validation.yml",
        ".github/workflows/database-preview-pages.yml",
        ".github/workflows/canonical-database.yml",
        "requirements-preview.txt",
        "scripts/phdnews_preview.py",
        "scripts/phdnews_preview_families.py",
        "scripts/phdnews_preview_incremental.py",
        "scripts/phdnews_preview_composite.py",
        "scripts/phdnews_preview_pr_snapshot.py",
        "scripts/phdnews_preview_artifact.py",
        "scripts/phdnews_preview_rebuild_all_prs.py",
        "scripts/phdnews_preview_pr_comment.py",
        "scripts/phdnews_preview_lifecycle.py",
        "scripts/check_pages_host_robots.py",
        "scripts/audit_phdnews_preview.py",
        "scripts/phdnews_preview_metrics.py",
        "scripts/benchmark_phdnews_preview_incremental.py",
        "scripts/phdnews_content.py",
        "scripts/content_security.py",
        "scripts/check_preview_validation_scope.py",
        "tests/test_check_pages_host_robots.py",
        "tests/test_check_preview_validation_scope.py",
        "Makefile",
    }
)

PREFIXES = (
    "migration/assets/legacy/phdnews-m/",
    "migration/assets/generated/content-media-fallbacks/",
    "content/",
    "schemas/phdnews/",
    "database/records/",
    "database/relationships/",
    "assets/fonts/vazir/",
    "assets/media/",
)

GLOB_PATTERNS = ("tests/test_phdnews_preview*.py",)


class ScopeError(ValueError):
    """Raised when changed-path scope cannot be determined safely."""


def is_preview_relevant(path: str) -> bool:
    if not isinstance(path, str) or not path:
        raise ScopeError("changed path is empty or not text")
    if (
        path.startswith("/")
        or "\\" in path
        or "\n" in path
        or "\r" in path
        or any(part in {"", ".", ".."} for part in path.split("/"))
    ):
        raise ScopeError(f"changed path is not a normalized repository path: {path!r}")
    return (
        path in EXACT_PATHS
        or any(path.startswith(prefix) for prefix in PREFIXES)
        or any(fnmatch.fnmatchcase(path, pattern) for pattern in GLOB_PATTERNS)
    )


def classify_paths(paths: Iterable[str]) -> tuple[bool, tuple[str, ...]]:
    normalized = tuple(sorted(set(paths)))
    relevant = tuple(path for path in normalized if is_preview_relevant(path))
    return bool(relevant), relevant


def changed_paths(
    base_sha: str,
    head_sha: str,
    *,
    repo_root: str | Path | None = None,
) -> tuple[str, ...]:
    if not SHA_RE.fullmatch(base_sha or "") or not SHA_RE.fullmatch(head_sha or ""):
        raise ScopeError("base and head must be full lowercase commit SHAs")
    result = subprocess.run(
        [
            "git",
            "diff",
            "--name-only",
            "--no-renames",
            "-z",
            f"{base_sha}...{head_sha}",
        ],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        detail = (result.stderr or "").strip()[:500]
        raise ScopeError(f"git diff failed ({result.returncode}): {detail}")
    return tuple(path for path in result.stdout.split("\0") if path)


def write_outputs(
    output_path: str | Path | None,
    *,
    run_preview: bool,
    changed_path_count: int,
    relevant_path_count: int,
) -> None:
    content = (
        f"run_preview={'true' if run_preview else 'false'}\n"
        f"changed_path_count={changed_path_count}\n"
        f"relevant_path_count={relevant_path_count}\n"
    )
    if output_path:
        with Path(output_path).open("a", encoding="utf-8") as handle:
            handle.write(content)
    else:
        sys.stdout.write(content)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-sha", required=True)
    parser.add_argument("--head-sha", required=True)
    parser.add_argument("--output")
    args = parser.parse_args(argv)

    try:
        paths = changed_paths(args.base_sha, args.head_sha)
        run_preview, relevant = classify_paths(paths)
    except ScopeError as exc:
        print(f"preview scope detection failed: {exc}", file=sys.stderr)
        return 2

    write_outputs(
        args.output,
        run_preview=run_preview,
        changed_path_count=len(paths),
        relevant_path_count=len(relevant),
    )
    print(
        f"preview scope: {len(paths)} changed path(s), "
        f"{len(relevant)} relevant; run_preview={'true' if run_preview else 'false'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
