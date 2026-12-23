#!/usr/bin/env python3
"""Build a trusted renderer worktree with allowlisted PR data and no PR code."""
from __future__ import annotations

import argparse
import hashlib
import io
import os
import json
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path, PurePosixPath


ALLOWED_PREFIXES = (
    "content/",
    "database/records/",
    "database/relationships/",
    "schemas/phdnews/",
    "assets/fonts/vazir/",
    "assets/media/",
    "migration/assets/generated/content-media-fallbacks/",
    "migration/assets/legacy/phdnews-m/",
)
UNSAFE_EXTENSIONS = {".py", ".js", ".mjs", ".cjs", ".sh", ".bash", ".zsh", ".exe", ".dll", ".so", ".dylib", ".jar", ".wasm", ".rb", ".pl", ".php", ".bat", ".cmd", ".ps1"}
PR_NUMBER = re.compile(r"^[1-9][0-9]{0,8}$")
SHA = re.compile(r"^[0-9a-f]{40}$")


class SnapshotError(ValueError):
    pass


def git(repo: Path, *args: str, env=None) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    return result.stdout.strip()


def _is_allowed(path: str, *, is_directory: bool = False) -> bool:
    normalized = path.rstrip("/")
    if is_directory and any(prefix.rstrip("/").startswith(normalized + "/") for prefix in ALLOWED_PREFIXES):
        return True
    return any(normalized == prefix.rstrip("/") or normalized.startswith(prefix) for prefix in ALLOWED_PREFIXES)


def _extract_archive(archive: bytes, destination: Path) -> list[str]:
    copied = []
    destination.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as bundle:
        for member in bundle.getmembers():
            raw = member.name
            path = PurePosixPath(raw)
            if path.is_absolute() or not path.parts or any(part in {"", ".", ".."} for part in path.parts):
                raise SnapshotError(f"unsafe archive path: {raw!r}")
            relative = path.as_posix()
            if not _is_allowed(relative, is_directory=member.isdir()):
                raise SnapshotError(f"archive contains a path outside the PR data allowlist: {relative}")
            if member.isdir():
                target = destination.joinpath(*path.parts)
                target.mkdir(parents=True, exist_ok=True)
                continue
            if not member.isfile() or member.issym() or member.islnk():
                raise SnapshotError(f"non-regular PR data entry is forbidden: {relative}")
            if member.mode & 0o111 or Path(relative).suffix.lower() in UNSAFE_EXTENSIONS:
                raise SnapshotError(f"executable PR data file is forbidden: {relative}")
            target = destination.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            source = bundle.extractfile(member)
            if source is None:
                raise SnapshotError(f"cannot read PR data file: {relative}")
            payload = source.read()
            if len(payload) != member.size:
                raise SnapshotError(f"truncated PR data file: {relative}")
            target.write_bytes(payload)
            copied.append(relative)
    return sorted(set(copied))


def prepare_snapshot(repo: Path, head_sha: str, base_sha: str, number: str, workspace: Path) -> dict:
    repo = repo.resolve()
    workspace = workspace.resolve()
    if not SHA.fullmatch(head_sha) or not SHA.fullmatch(base_sha):
        raise SnapshotError("head and base must be full lowercase 40-character commit SHAs")
    if not PR_NUMBER.fullmatch(str(number)):
        raise SnapshotError("invalid PR number")
    main_sha = git(repo, "rev-parse", "HEAD")
    if main_sha != base_sha:
        raise SnapshotError(f"trusted checkout must equal base SHA: checkout={main_sha} base={base_sha}")
    git(repo, "cat-file", "-e", f"{head_sha}^{{commit}}")
    merge_result = subprocess.run(
        ["git", "-C", str(repo), "merge-tree", "--write-tree", base_sha, head_sha],
        check=False,
        capture_output=True,
        text=True,
    )
    if merge_result.returncode != 0:
        detail = (merge_result.stderr or merge_result.stdout).strip()
        raise SnapshotError(f"PR cannot be merged cleanly onto the current base: {detail[:1200]}")
    merge_tree_sha = merge_result.stdout.strip().splitlines()[0]
    if not SHA.fullmatch(merge_tree_sha):
        raise SnapshotError("git merge-tree returned an invalid merge tree SHA")
    if workspace.exists():
        raise SnapshotError(f"workspace already exists: {workspace}")
    workspace.parent.mkdir(parents=True, exist_ok=True)
    git(repo, "worktree", "add", "--detach", str(workspace), base_sha)

    try:
        archive_paths = []
        for prefix in ALLOWED_PREFIXES:
            pathspec = prefix.rstrip("/")
            present = subprocess.run(
                ["git", "-C", str(repo), "cat-file", "-e", f"{merge_tree_sha}:{pathspec}"],
                check=False,
                capture_output=True,
            ).returncode == 0
            if present:
                archive_paths.append(pathspec)
        archive = (
            subprocess.run(
                ["git", "-C", str(repo), "archive", "--format=tar", merge_tree_sha, "--", *archive_paths],
                check=True,
                capture_output=True,
            ).stdout
            if archive_paths else b""
        )
        for relative in ALLOWED_PREFIXES:
            target = workspace / relative.rstrip("/")
            if target.is_symlink():
                raise SnapshotError(f"trusted base has unexpected symlink at data root: {relative}")
            if target.exists():
                if target.is_dir():
                    shutil.rmtree(target)
                else:
                    target.unlink()
        copied = _extract_archive(archive, workspace) if archive else []

        # Only the allowlisted data tree is staged. All executable files and
        # workflow/build configuration remain byte-for-byte from trusted base.
        git(workspace, "add", "-A")
        tree_sha = git(workspace, "write-tree")
        commit_date = git(repo, "show", "-s", "--format=%cI", head_sha)
        env = {
            **os.environ,
            "GIT_AUTHOR_NAME": "MDP Trusted Preview Builder",
            "GIT_AUTHOR_EMAIL": "mdp-preview-builder@users.noreply.github.com",
            "GIT_COMMITTER_NAME": "MDP Trusted Preview Builder",
            "GIT_COMMITTER_EMAIL": "mdp-preview-builder@users.noreply.github.com",
            # Stable metadata keeps the synthetic render tree SHA stable for
            # identical PR head/base/data, which is essential for cache reuse.
            "GIT_AUTHOR_DATE": commit_date,
            "GIT_COMMITTER_DATE": commit_date,
        }
        synthetic_sha = subprocess.run(
            ["git", "-C", str(workspace), "commit-tree", tree_sha, "-p", base_sha, "-m", f"MDP trusted data snapshot for PR #{number} at {head_sha}"],
            check=True,
            capture_output=True,
            text=True,
            env=env,
        ).stdout.strip()
        git(workspace, "reset", "--hard", synthetic_sha)
        actual = git(workspace, "rev-parse", "HEAD")
        if actual != synthetic_sha:
            raise SnapshotError("synthetic trusted snapshot HEAD verification failed")
        for path in workspace.rglob("*.py"):
            if path.is_relative_to(workspace) and path.relative_to(workspace).as_posix().startswith("scripts/"):
                trusted_path = repo / path.relative_to(workspace)
                if trusted_path.is_file() and path.read_bytes() != trusted_path.read_bytes():
                    raise SnapshotError(f"PR executable code replaced trusted renderer code: {path}")
        digest = hashlib.sha256()
        for relative in copied:
            path = workspace / relative
            digest.update(relative.encode("utf-8"))
            digest.update(b"\0")
            digest.update(hashlib.sha256(path.read_bytes()).digest())
        return {
            "pr_number": int(number),
            "pr_head_sha": head_sha,
            "base_sha": base_sha,
            "pr_merge_tree_sha": merge_tree_sha,
            "trusted_renderer_base_sha": base_sha,
            "render_tree_sha": synthetic_sha,
            "render_tree_sha256": digest.hexdigest(),
            "copied_paths": copied,
            "copied_file_count": len(copied),
        }
    except Exception:
        subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", str(workspace)], check=False, capture_output=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--head-sha", required=True)
    parser.add_argument("--base-sha", required=True)
    parser.add_argument("--number", required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = prepare_snapshot(args.repository, args.head_sha, args.base_sha, args.number, args.workspace)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except (SnapshotError, OSError, subprocess.CalledProcessError, tarfile.TarError) as exc:
        print(f"PR snapshot error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
