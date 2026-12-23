#!/usr/bin/env python3
"""Safely compose stable and pull-request previews into one complete Pages tree."""
from __future__ import annotations

import argparse
import hashlib
import html
import re
from html.parser import HTMLParser
import shutil
import sys
import tempfile
from pathlib import Path


PR_NAME = re.compile(r"^[1-9][0-9]{0,8}$")
FORBIDDEN_ROOT_FILES = {"robots.txt", ".nojekyll"}


class CompositeError(ValueError):
    pass


def _validate_tree(root: Path) -> None:
    if root.is_symlink() or not root.is_dir():
        raise CompositeError(f"expected a real directory: {root}")
    for path in root.rglob("*"):
        if path.is_symlink():
            raise CompositeError(f"symlink is forbidden in Pages input: {path}")
        if not (path.is_dir() or path.is_file()):
            raise CompositeError(f"unsupported filesystem entry: {path}")


def _copy_tree(source: Path, destination: Path, *, skip_root_names=()) -> None:
    _validate_tree(source)
    destination.mkdir(parents=True, exist_ok=True)
    skipped = set(skip_root_names)
    for item in source.iterdir():
        if item.name in skipped:
            continue
        target = destination / item.name
        if item.is_dir():
            shutil.copytree(item, target, dirs_exist_ok=True)
        elif item.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)


def _safe_pr_dir(site: Path, number: str) -> Path:
    if not PR_NAME.fullmatch(str(number)):
        raise CompositeError(f"invalid pull request number: {number!r}")
    previews = site / "previews"
    if previews.is_symlink() or (previews.exists() and not previews.is_dir()):
        raise CompositeError("previews path must be a real directory")
    target = previews / f"pr-{number}"
    if target.parent.resolve() != previews.resolve():
        raise CompositeError("preview path escaped the Pages root")
    if target.is_symlink():
        raise CompositeError("existing PR preview path is a symlink")
    return target


class _PreviewMetadataParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "aside":
            return
        values = dict(attrs)
        classes = set((values.get("class") or "").split())
        if "mdp-pr-preview" in classes:
            self.items.append({
                "number": values.get("data-pr-number", ""),
                "head_sha": values.get("data-head-sha", ""),
                "base_sha": values.get("data-base-sha", ""),
                "renderer_version": values.get("data-renderer-version", ""),
            })


def preview_inventory(site: Path) -> dict[str, dict[str, str]]:
    """Read exact source identity embedded in each published PR preview."""
    site = site.resolve()
    previews = site / "previews"
    if not previews.exists():
        return {}
    if previews.is_symlink() or not previews.is_dir():
        raise CompositeError("previews path must be a real directory")
    result = {}
    for child in sorted(previews.iterdir()):
        match = re.fullmatch(r"pr-([1-9][0-9]{0,8})", child.name)
        if not match or child.is_symlink() or not child.is_dir():
            raise CompositeError(f"unexpected entry under previews/: {child.name}")
        number = match.group(1)
        index = child / "index.html"
        if index.is_symlink() or not index.is_file():
            raise CompositeError(f"PR preview {number} has no regular index.html")
        parser = _PreviewMetadataParser()
        try:
            parser.feed(index.read_text(encoding="utf-8"))
            parser.close()
        except (OSError, UnicodeError, ValueError) as exc:
            raise CompositeError(f"cannot read PR preview metadata for {number}: {exc}") from exc
        if len(parser.items) != 1:
            raise CompositeError(f"PR preview {number} must contain exactly one metadata banner")
        metadata = parser.items[0]
        if (
            metadata["number"] != number
            or not re.fullmatch(r"[0-9a-f]{40}", metadata["head_sha"])
            or not re.fullmatch(r"[0-9a-f]{40}", metadata["base_sha"])
            or not metadata["renderer_version"]
        ):
            raise CompositeError(f"PR preview {number} has incomplete or inconsistent source metadata")
        result[number] = metadata
    return result


def inventory_matches(
    site: Path,
    expected_prs: list[dict],
    renderer_version: str,
    *,
    ignore_numbers: set[str] | None = None,
) -> bool:
    ignored = {str(value) for value in (ignore_numbers or set())}
    expected = {
        str(item["number"]): {
            "number": str(item["number"]),
            "head_sha": item["head_sha"],
            "base_sha": item["base_sha"],
            "renderer_version": renderer_version,
        }
        for item in expected_prs
        if str(item["number"]) not in ignored
    }
    actual = {
        number: metadata
        for number, metadata in preview_inventory(site).items()
        if number not in ignored
    }
    return actual == expected


def tree_digest(root: Path) -> str:
    _validate_tree(root)
    digest = hashlib.sha256()
    for path in sorted((p for p in root.rglob("*") if p.is_file()), key=lambda p: p.relative_to(root).as_posix()):
        relative = path.relative_to(root).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def replace_stable(site: Path, generated: Path) -> None:
    """Replace the stable root while preserving every existing PR subtree."""
    if not site.exists():
        site.mkdir(parents=True)
    _validate_tree(site)
    _validate_tree(generated)
    if (generated / "previews").exists():
        raise CompositeError("stable renderer output must not own the composite previews/ directory")
    with tempfile.TemporaryDirectory(prefix="mdp-pr-preserve-", dir=site.parent) as temp:
        preserved = Path(temp) / "previews"
        current = site / "previews"
        if current.exists():
            if current.is_symlink():
                raise CompositeError("existing previews directory is a symlink")
            shutil.copytree(current, preserved)
        for child in list(site.iterdir()):
            if child.name == "previews":
                continue
            if child.is_symlink():
                raise CompositeError(f"symlink in existing Pages root: {child}")
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
        _copy_tree(generated, site)
        if preserved.exists():
            shutil.copytree(preserved, site / "previews", dirs_exist_ok=True)


def _annotate_index(index: Path, number: str, head_sha: str, base_sha: str, renderer_version: str) -> None:
    if not index.is_file() or index.is_symlink():
        raise CompositeError("PR preview must contain a regular index.html")
    source = index.read_text(encoding="utf-8")
    match = re.search(r"<body(?:\s[^>]*)?>", source, flags=re.IGNORECASE)
    if not match:
        raise CompositeError("PR preview index has no body element")
    banner = (
        '<aside class="mdp-pr-preview" aria-label="Pull request preview"'
        f' data-pr-number="{html.escape(number, quote=True)}"'
        f' data-head-sha="{html.escape(head_sha, quote=True)}"'
        f' data-base-sha="{html.escape(base_sha, quote=True)}"'
        f' data-renderer-version="{html.escape(renderer_version, quote=True)}">'
        "<p><strong>Pull request preview</strong></p>"
        f"<p>PR #{html.escape(number)} · source <code>{html.escape(head_sha)}</code></p>"
        f"<p>base <code>{html.escape(base_sha)}</code> · renderer <code>{html.escape(renderer_version)}</code></p>"
        "</aside>"
    )
    source = source[:match.end()] + banner + source[match.end():]
    index.write_text(source, encoding="utf-8")


def add_pr(site: Path, generated: Path, number: str, head_sha: str, base_sha: str, renderer_version: str) -> str:
    _validate_tree(site)
    _validate_tree(generated)
    if (generated / "previews").exists():
        raise CompositeError("individual PR renderer output must not contain a composite previews/ directory")
    for label, value in (("head SHA", head_sha), ("base SHA", base_sha)):
        if not re.fullmatch(r"[0-9a-f]{40}", value):
            raise CompositeError(f"invalid {label}: {value!r}")
    if not renderer_version or any(ch in renderer_version for ch in "\r\n<>"):
        raise CompositeError("invalid renderer version")
    target = _safe_pr_dir(site, number)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    _copy_tree(generated, target, skip_root_names=FORBIDDEN_ROOT_FILES)
    _annotate_index(target / "index.html", str(number), head_sha, base_sha, renderer_version)
    return tree_digest(target)


def clear_pr_previews(site: Path) -> int:
    """Remove the disposable PR subtree before rebuilding it from GitHub source of truth."""
    _validate_tree(site)
    previews = site / "previews"
    if not previews.exists():
        return 0
    if previews.is_symlink() or not previews.is_dir():
        raise CompositeError("previews path must be a real directory")
    count = sum(1 for child in previews.iterdir())
    shutil.rmtree(previews)
    return count


def remove_pr(site: Path, number: str) -> bool:
    _validate_tree(site)
    target = _safe_pr_dir(site, number)
    if not target.exists():
        return False
    if not target.is_dir():
        raise CompositeError("existing PR preview path is not a directory")
    shutil.rmtree(target)
    previews = site / "previews"
    if previews.exists() and not any(previews.iterdir()):
        previews.rmdir()
    return True


def prune_prs(site: Path, active_numbers: set[str]) -> list[str]:
    _validate_tree(site)
    previews = site / "previews"
    if not previews.exists():
        return []
    if previews.is_symlink() or not previews.is_dir():
        raise CompositeError("previews path must be a real directory")
    removed = []
    for child in list(previews.iterdir()):
        match = re.fullmatch(r"pr-([1-9][0-9]{0,8})", child.name)
        if not match:
            raise CompositeError(f"unexpected entry under previews/: {child.name}")
        if match.group(1) not in active_numbers:
            if child.is_symlink():
                raise CompositeError(f"symlink under previews/: {child}")
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
            removed.append(match.group(1))
    if previews.exists() and not any(previews.iterdir()):
        previews.rmdir()
    return sorted(removed, key=int)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    stable = sub.add_parser("replace-stable")
    stable.add_argument("--site", type=Path, required=True)
    stable.add_argument("--generated", type=Path, required=True)
    add = sub.add_parser("add-pr")
    add.add_argument("--site", type=Path, required=True)
    add.add_argument("--generated", type=Path, required=True)
    add.add_argument("--number", required=True)
    add.add_argument("--head-sha", required=True)
    add.add_argument("--base-sha", required=True)
    add.add_argument("--renderer-version", required=True)
    remove = sub.add_parser("remove-pr")
    remove.add_argument("--site", type=Path, required=True)
    remove.add_argument("--number", required=True)
    clear = sub.add_parser("clear-prs")
    clear.add_argument("--site", type=Path, required=True)
    prune = sub.add_parser("prune")
    prune.add_argument("--site", type=Path, required=True)
    prune.add_argument("--active", default="")
    args = parser.parse_args()
    try:
        if args.command == "replace-stable":
            replace_stable(args.site, args.generated)
            result = {"status": "ok", "operation": args.command}
        elif args.command == "add-pr":
            digest = add_pr(args.site, args.generated, args.number, args.head_sha, args.base_sha, args.renderer_version)
            result = {"status": "ok", "operation": args.command, "pr": int(args.number), "tree_sha256": digest}
        elif args.command == "remove-pr":
            result = {"status": "ok", "operation": args.command, "removed": remove_pr(args.site, args.number)}
        elif args.command == "clear-prs":
            result = {"status": "ok", "operation": args.command, "removed_count": clear_pr_previews(args.site)}
        else:
            active = {value for value in args.active.split(",") if value}
            removed = prune_prs(args.site, active)
            result = {"status": "ok", "operation": args.command, "removed": removed}
        import json
        print(json.dumps(result, sort_keys=True))
        return 0
    except (CompositeError, OSError, UnicodeError) as exc:
        print(f"composite preview error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
