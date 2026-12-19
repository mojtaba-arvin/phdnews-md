#!/usr/bin/env python3
"""Promote pinned discussion Build drafts into the clean Markdown database."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import phdnews_content as content


class DiscussionError(ValueError):
    pass


class MarkdownRenderer(HTMLParser):
    """Small allowlisted renderer; unsupported markup is reported, never executed."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.stack = []
        self.exceptions = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {"script", "style", "iframe", "object", "embed"}:
            self.stack.append(("suppress", tag))
            return
        if any(kind == "suppress" for kind, _ in self.stack):
            return
        mapping = {"p": "\n\n", "br": "  \n", "strong": "**", "b": "**",
                   "em": "*", "i": "*", "blockquote": "\n> ",
                   "ul": "\n", "ol": "\n", "li": "\n- "}
        if tag == "a":
            href = (attrs.get("href") or "").strip()
            if href.startswith(("https://", "http://", "mailto:")):
                self.out.append("[")
                self.stack.append(("link", href))
            else:
                self.exceptions.append({"kind":"unsafe_or_missing_link","href":href})
                self.stack.append(("drop_link", ""))
        elif tag in mapping:
            self.out.append(mapping[tag])
            if tag in {"strong","b","em","i","blockquote"}:
                self.stack.append(("close", mapping[tag]))
        elif tag not in {"span", "div"}:
            self.exceptions.append({"kind":"unsupported_tag","tag":tag})

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1][0] == "suppress":
            self.stack.pop()
            return
        if self.stack and self.stack[-1][0] in {"link","drop_link"} and tag == "a":
            kind, href = self.stack.pop()
            if kind == "link": self.out.append("](" + href.replace(")", "%29") + ")")
        elif self.stack and self.stack[-1][0] == "close":
            _, token = self.stack.pop()
            self.out.append(token)

    def handle_data(self, data):
        if not any(kind == "suppress" for kind, _ in self.stack):
            self.out.append(data)

    def finish(self):
        raw = html.unescape("".join(self.out)).replace("\xa0", " ")
        raw = re.sub(r"[ \t]+", " ", raw)
        raw = re.sub(r" *\n *", "\n", raw)
        raw = re.sub(r"\n{3,}", "\n\n", raw).strip()
        return raw + "\n" if raw else ""


def render(source: str):
    parser = MarkdownRenderer()
    parser.feed(source or "")
    parser.close()
    return parser.finish(), parser.exceptions


def build(root: Path):
    draft_dir = root / "migration/intermediate/markdown-drafts/discussions"
    manifest_path = root / "migration/intermediate/discussion-markdown-draft-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows = manifest.get("records", [])
    if manifest.get("count") != 45 or len(rows) != 45:
        raise DiscussionError("discussion manifest must contain exactly 45 records")
    keys = [row.get("permalink_key") for row in rows]
    if len(set(keys)) != 45 or any(not re.fullmatch(r"[a-zA-Z0-9_-]+", str(k)) for k in keys):
        raise DiscussionError("discussion manifest has missing or duplicate permalink keys")
    roles = Counter(row.get("role") for row in rows)
    if roles != Counter({"topic":31,"reply":14}):
        raise DiscussionError(f"unexpected discussion role inventory: {dict(roles)}")

    source = {}
    exceptions = []
    for row in rows:
        key = row["permalink_key"]
        path = root / row["markdown_path"]
        if not path.is_file():
            raise DiscussionError(f"missing draft: {path}")
        envelope, raw_body = content.parse_document(path)
        payload = json.loads(envelope["record_json"])
        identity = payload.get("identity", {})
        rel = payload.get("relationships", {})
        if identity.get("permalink_key") != key:
            raise DiscussionError(f"{key}: manifest/frontmatter identity mismatch")
        if payload.get("source", {}).get("build_commit") != manifest.get("source_build_commit"):
            raise DiscussionError(f"{key}: source Build pin mismatch")
        body, losses = render(raw_body)
        if not body.strip():
            raise DiscussionError(f"{key}: empty discussion body")
        if len(body.strip()) < 1:
            raise DiscussionError(f"{key}: empty rendered body")
        source[key] = (payload, body)
        for loss in losses:
            exceptions.append({"permalink_key":key, **loss})

    planned = {}
    root_for = {}
    for key in keys:
        payload, body = source[key]
        rel = payload.get("relationships", {})
        parent_key = rel.get("parent_permalink_key")
        root_key = rel.get("thread_root_permalink_key")
        if parent_key and parent_key not in source:
            raise DiscussionError(f"{key}: missing parent {parent_key}")
        if not root_key or root_key not in source:
            raise DiscussionError(f"{key}: missing thread root {root_key}")
        if parent_key is None and root_key != key:
            raise DiscussionError(f"{key}: root entry must reference itself")
        if parent_key is not None and parent_key == key:
            raise DiscussionError(f"{key}: self-parent cycle")
        root_for[key] = root_key
        dates = payload.get("dates", {})
        raw = payload.get("raw_non_body_projection_json", {})
        user = ((raw.get("usr") or {}).get("node") or {})
        display_name = user.get("fn")
        author = {"identity_status":"not_exposed","author_id":None}
        if display_name:
            author["identity_status"] = "unresolved"
            author["display_name"] = display_name
        record = {
            "id": f"discussion_entry:{key}",
            "type": "discussion_entry",
            "schema_version": 1,
            "permalink_key": key,
            "comment_type": payload.get("identity",{}).get("comment_type"),
            "body_format": "markdown",
            "parent_id": f"discussion_entry:{parent_key}" if parent_key else None,
            "parent_permalink_key": parent_key,
            "thread_root_id": f"discussion_entry:{root_key}",
            "commented_on_id": None,
            "has_parent": bool(parent_key),
            "reply_count": raw.get("rc"),
            "comment_count": raw.get("cc"),
            "moderation_status": "unknown",
            "author": author,
            "legacy": {
                "source_container_key": rel.get("commented_on_post_key"),
                "source_container_uri": rel.get("commented_on_post_uri"),
                "source_container_body_status": "unavailable_in_pinned_build",
                "date_projection_dt": dates.get("date_projection_dt"),
                "date_projection_hm": dates.get("date_projection_hm"),
                "jalali_date": dates.get("jalali_date"),
                "source_comment_type": payload.get("identity",{}).get("comment_type"),
                "source_repository": payload.get("source",{}).get("repository"),
                "source_commit": payload.get("source",{}).get("source_commit"),
                "source_build_commit": payload.get("source",{}).get("build_commit"),
                "source_payload_path": payload.get("source",{}).get("payload_path"),
            },
        }
        planned[key] = (record, body)

    for key, (record, _) in planned.items():
        parent = record["parent_permalink_key"]
        if parent and root_for[parent] != record["thread_root_id"].split(":",1)[1]:
            raise DiscussionError(f"{key}: parent and thread root disagree")
        seen, cursor = set(), key
        while cursor:
            if cursor in seen:
                raise DiscussionError(f"{key}: cycle in parent graph")
            seen.add(cursor)
            cursor = planned[cursor][0]["parent_permalink_key"]

    records, errors = content.load_dataset()
    if errors:
        raise DiscussionError("canonical dataset invalid: " + "; ".join(errors[:20]))
    schemas, registry = content.load_schema_registry()
    outputs = {}
    for key, (record, body) in planned.items():
        identity = record["id"]
        target = root / "database/records/discussions" / f"{key}.md"
        if identity in records:
            prior, prior_path, prior_body = records[identity]
            if prior != record or prior_body.rstrip() != body.rstrip():
                raise DiscussionError(f"refusing to overwrite curated record {identity}")
            continue
        if target.exists():
            raise DiscussionError(f"target path already exists without matching canonical ID: {target}")
        schema_errors = content.validate_record(record, target, schemas, registry)
        if schema_errors:
            raise DiscussionError("; ".join(schema_errors))
        outputs[target] = content.serialize_document(record, body)

    # Validate combined dataset, including discussion graph references.
    combined = dict(records)
    for target, serialized in outputs.items():
        temp_record, temp_body = content.parse_text(serialized) if hasattr(content,"parse_text") else (None,None)
        key = target.stem
        record, body = planned[key]
        combined[record["id"]] = (record, target, body)
    for key, (record, body) in planned.items():
        errs = content.validate_references(record, combined, root / "database/records/discussions" / f"{key}.md")
        if errs:
            raise DiscussionError("; ".join(errs))
    report = {
        "schema_version":1,"status":"passed","source_build_commit":manifest["source_build_commit"],
        "source_commit":manifest["source_commit"],"expected_count":45,"topics":31,"replies":14,
        "promoted_or_unchanged":45,"new_files":len(outputs),
        "validation":{"schema_errors":0,"reference_errors":0,"graph_errors":0},
        "conversion_exceptions":exceptions,
        "container_body":{"key":"964e","status":"unavailable_in_pinned_build"},
    }
    return outputs, report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--report", default="migration/reports/discussion-promotion.json")
    args = parser.parse_args()
    if args.write == args.check:
        parser.error("choose exactly one of --write or --check")
    try:
        outputs, report = build(ROOT)
        report_path = ROOT / args.report
        serialized_report = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        if args.check:
            stale = [str(p.relative_to(ROOT)) for p,v in outputs.items() if not p.exists() or p.read_text(encoding="utf-8") != v]
            if stale: raise DiscussionError("canonical discussion output differs: " + ", ".join(stale[:20]))
            if not report_path.exists() or report_path.read_text(encoding="utf-8") != serialized_report:
                raise DiscussionError("discussion promotion report is stale")
        else:
            for path, value in outputs.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(value, encoding="utf-8", newline="\n")
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(serialized_report, encoding="utf-8", newline="\n")
        print(json.dumps({"status":"passed","new_files":len(outputs),"report":args.report}, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"discussion promotion failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
