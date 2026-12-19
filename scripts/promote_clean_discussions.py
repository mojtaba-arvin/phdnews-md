#!/usr/bin/env python3
"""Deterministically promote pinned Build discussion drafts into clean records."""
from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.content_security import validate_url_destination
MANIFEST = ROOT / "migration/intermediate/discussion-markdown-draft-manifest.json"
DRAFTS = ROOT / "migration/intermediate/markdown-drafts/discussions"
OUTPUT = ROOT / "database/records/discussions"
REPORT_DEFAULT = ROOT / "migration/reconciliation/discussion-promotion-report.json"
SOURCE_REPOSITORY = "p1458/phdnews"
SOURCE_COMMIT = "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4"
BUILD_COMMIT = "31e75b2f20d89b7b19db34a005246ea83cd8fae3"

class PromotionError(ValueError): pass

def parse_draft(path: Path):
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---\n") or "\n---\n" not in raw:
        raise PromotionError(f"{path}: invalid YAML frontmatter delimiters")
    head, body = raw[4:].split("\n---\n", 1)
    front = yaml.safe_load(head)
    if not isinstance(front, dict):
        raise PromotionError(f"{path}: frontmatter must be an object")
    try:
        projection = json.loads(front["record_json"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise PromotionError(f"{path}: invalid record_json: {exc}") from exc
    if not isinstance(projection, dict):
        raise PromotionError(f"{path}: record_json must be an object")
    return projection, body.lstrip("\n")

def html_to_markdown(value: str):
    from html.parser import HTMLParser
    class Converter(HTMLParser):
        allowed = {"p", "br", "strong", "b", "em", "i", "ul", "ol", "li", "blockquote", "h2", "h3", "h4", "a", "hr", "sup", "sub", "span"}
        def __init__(self):
            super().__init__(convert_charrefs=True); self.out=[]; self.stack=[]; self.exceptions=[]; self.suppress=0
        def handle_starttag(self, tag, attrs):
            attrs=dict(attrs)
            if tag in {"script","style"}: self.suppress += 1; self.exceptions.append({"kind":"unsafe_or_noncontent_element_removed","tag":tag}); return
            if self.suppress: return
            if tag not in self.allowed:
                self.exceptions.append({"kind":"unsupported_html_tag","tag":tag})
            if tag in {"p","h2","h3","h4","ul","ol","blockquote"}: self.out.append("\n\n")
            if tag in {"strong","b"}: self.out.append("**")
            if tag in {"em","i"}: self.out.append("*")
            if tag in {"h2","h3","h4"}: self.out.append("#" * ({"h2":2,"h3":3,"h4":4}[tag])+" ")
            if tag=="li": self.out.append("\n- ")
            if tag=="br": self.out.append("  \n")
            if tag=="hr": self.out.append("\n\n---\n\n")
            if tag=="blockquote": self.out.append("> ")
            if tag=="a":
                href=attrs.get("href","")
                if validate_url_destination(href, user_generated=True) is None: self.out.append("["); self.stack.append(("a",href))
                else:
                    if href: self.exceptions.append({"kind":"unresolved_or_unsafe_link","value":href})
                    self.stack.append(("a",None))
            if tag=="sup": self.exceptions.append({"kind":"superscript_semantics_flattened"})
            if tag=="sub": self.exceptions.append({"kind":"subscript_semantics_flattened"})
        def handle_endtag(self, tag):
            if tag in {"script","style"} and self.suppress: self.suppress-=1; return
            if self.suppress: return
            if tag in {"strong","b"}: self.out.append("**")
            if tag in {"em","i"}: self.out.append("*")
            if tag=="a" and self.stack:
                _,href=self.stack.pop()
                if href: self.out.append(f"]({href})")
            if tag in {"p","h2","h3","h4","ul","ol","blockquote"}: self.out.append("\n\n")
        def handle_data(self,data):
            if not self.suppress: self.out.append(data.replace("\xa0"," "))
    parser=Converter(); parser.feed(value or ""); parser.close()
    import re
    body=re.sub(r"[ \t]+\n","\n","".join(parser.out))
    body=re.sub(r"\n{3,}","\n\n",body).strip()
    return body, parser.exceptions

def build_records():
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("count") != 45 or len(manifest.get("records",[])) != 45:
        raise PromotionError("manifest must contain exactly 45 records")
    if manifest.get("source_commit") != SOURCE_COMMIT or manifest.get("source_build_commit") != BUILD_COMMIT:
        raise PromotionError("manifest source pins do not match the reviewed contract")
    rows={}; report=[]; exceptions=[]
    for item in manifest["records"]:
        key=item.get("permalink_key")
        if not isinstance(key,str) or not key or key in rows: raise PromotionError(f"invalid or duplicate permalink_key: {key!r}")
        path=ROOT/item["markdown_path"]
        projection,html=parse_draft(path)
        ident=projection.get("identity",{}); rel=projection.get("relationships",{})
        if ident.get("permalink_key") != key: raise PromotionError(f"{path}: manifest/projection identity mismatch")
        if ident.get("comment_type") not in {"topic","comment"}: raise PromotionError(f"{path}: unsupported comment_type")
        body,issues=html_to_markdown(html); exceptions.extend(dict(x,owner=key) for x in issues)
        raw=projection.get("raw_non_body_projection_json",{})
        author_name=((raw.get("usr") or {}).get("node") or {}).get("fn")
        parent_key=rel.get("parent_permalink_key")
        root_key=rel.get("thread_root_permalink_key")
        record={
          "id":f"discussion_entry:{key}","type":"discussion_entry","schema_version":1,
          "permalink_key":key,"comment_type":ident["comment_type"],"body_format":"markdown",
          "parent_id":f"discussion_entry:{parent_key}" if parent_key else None,
          "parent_permalink_key":parent_key,
          "thread_root_id":f"discussion_entry:{root_key}" if root_key else f"discussion_entry:{key}",
          "has_parent":bool(parent_key),"reply_count":raw.get("rc") if isinstance(raw.get("rc"),int) else None,
          "comment_count":raw.get("cc") if isinstance(raw.get("cc"),int) else None,
          "moderation_status":"unknown",
          "author":{"identity_status":"unresolved" if author_name else "not_exposed","display_name":author_name},
          "legacy":{"source_date_projection":projection.get("dates",{}),"source_container":{"key":rel.get("commented_on_post_key"),"uri":rel.get("commented_on_post_uri"),"record_type":"source_record","disposition":"metadata_only_body_unavailable"},"raw_non_body_projection":raw},
          "source_ids":[{"source":SOURCE_REPOSITORY,"namespace":"build_permalink_key","value":key,"locator":projection.get("source",{}).get("payload_path","")}],
          "provenance":{"origin":"legacy_migration","recorded_at":"2026-12-19T00:00:00Z","extraction_run":"discussion-build-"+BUILD_COMMIT[:12],"source_repository":SOURCE_REPOSITORY,"source_commit":SOURCE_COMMIT,"source_build_commit":BUILD_COMMIT,"source_path":projection.get("source",{}).get("payload_path",""),"extractor_version":"discussion-draft-promoter/1","mapping_rule_version":"discussion-canonicalization/1"}
        }
        rows[key]=(record,body,path)
    roots=sum(1 for r,_,_ in rows.values() if r["comment_type"]=="topic")
    replies=sum(1 for r,_,_ in rows.values() if r["comment_type"]=="comment")
    if (roots,replies)!=(31,14): raise PromotionError(f"unexpected topic/reply inventory: {roots}/{replies}")
    for key,(record,body,path) in rows.items():
        parent=record["parent_permalink_key"]; root=record["thread_root_id"].split(":",1)[1]
        if parent and parent not in rows: raise PromotionError(f"{key}: missing parent {parent}")
        if root not in rows or rows[root][0]["comment_type"]!="topic": raise PromotionError(f"{key}: missing/non-topic root {root}")
        if (record["comment_type"]=="topic") != (parent is None): raise PromotionError(f"{key}: topic/reply parent mismatch")
        seen={key}; cursor=parent
        while cursor:
            if cursor in seen: raise PromotionError(f"{key}: parent cycle")
            seen.add(cursor); cursor=rows[cursor][0]["parent_permalink_key"]
        if record["comment_type"]=="comment" and root not in seen: raise PromotionError(f"{key}: root not in parent chain")
        report.append({"id":record["id"],"path":str((OUTPUT/f"{key}.md").relative_to(ROOT)),"body_sha256":hashlib.sha256(body.encode()).hexdigest()})
    return rows,{"schema_version":1,"status":"staged_pending_review","source":{"repository":SOURCE_REPOSITORY,"source_commit":SOURCE_COMMIT,"build_commit":BUILD_COMMIT},"inventory":{"total":len(rows),"topics":roots,"replies":replies},"conversion":{"exception_count":len(exceptions),"exceptions":exceptions},"records":sorted(report,key=lambda x:x["id"])}

def main():
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group(required=True); mode.add_argument("--write",action="store_true"); mode.add_argument("--check",action="store_true"); mode.add_argument("--dry-run",action="store_true")
    parser.add_argument("--report",type=Path,default=REPORT_DEFAULT)
    args=parser.parse_args()
    try:
        rows,report=build_records()
        mismatches=[]
        for key,(record,body,source) in rows.items():
            target=OUTPUT/f"{key}.md"
            from scripts.phdnews_content import serialize_document, load_schema_registry, validate_record
            schemas, registry = load_schema_registry()
            validation = validate_record(record, source, schemas, registry)
            if validation: raise PromotionError("\\n".join(validation))
            rendered=serialize_document(record,body)
            if args.check:
                if not target.exists() or target.read_text(encoding="utf-8")!=rendered: mismatches.append(str(target.relative_to(ROOT)))
            elif args.write:
                if target.exists() and target.read_text(encoding="utf-8")!=rendered: raise PromotionError(f"refusing to overwrite differing canonical record: {target}")
                target.parent.mkdir(parents=True,exist_ok=True); target.write_text(rendered,encoding="utf-8",newline="\n")
        if args.check and mismatches: raise PromotionError("generated output differs: "+", ".join(mismatches[:20]))
        if args.write:
            args.report.parent.mkdir(parents=True,exist_ok=True)
            args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        if args.dry_run: print(json.dumps(report,ensure_ascii=False,indent=2))
        else: print(f"Discussion promotion {'check' if args.check else 'write'} passed: 45 records; report exceptions={report['conversion']['exception_count']}")
    except Exception as exc:
        print(str(exc),file=sys.stderr); return 1
    return 0
if __name__=="__main__": raise SystemExit(main())
