#!/usr/bin/env python3
"""Read and safely author PhDNews clean canonical Markdown records."""
from __future__ import annotations
import argparse, copy, hashlib, json, math, re, subprocess, sys, uuid
import yaml

try:
    from scripts.content_security import validate_markdown_body
except ModuleNotFoundError:
    from content_security import validate_markdown_body
try:
    from scripts.phdnews_content_writes import add_write_commands, validate_candidate, verify_write_context
except ModuleNotFoundError:
    from phdnews_content_writes import add_write_commands, validate_candidate, verify_write_context
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "database" / "records"
RELATIONSHIPS = ROOT / "database" / "relationships"
SCHEMAS = ROOT / "schemas" / "phdnews"
SCHEMA_FILES = {
    "article": "article-v1.schema.json",
    "author": "author-v1.schema.json",
    "media_asset": "media-asset-v1.schema.json",
    "discussion_entry": "discussion-entry-v1.schema.json",
    "category": "taxonomy-term-v1.schema.json",
    "tag": "taxonomy-term-v1.schema.json",
    "topic": "taxonomy-term-v1.schema.json",
    "relationship": "relationship-v1.schema.json",
    "page_definition": "page-definition-v1.schema.json",
    "menu": "menu-v1.schema.json",
    "icon": "icon-v1.schema.json",
    "icon_map": "icon-map-v1.schema.json",
    "migration_exception": "migration-exception-v1.schema.json",
    "design_token": "design-token-v1.schema.json",
    "theme": "theme-v1.schema.json",
    "responsive_contract": "responsive-contract-v1.schema.json",
    "site_setting": "site-setting-v1.schema.json",
    "creative": "creative-v1.schema.json",
    "placement": "placement-v1.schema.json",
}
VERSIONED_SCHEMA_FILES = {
    ("media_asset", 2): "media-asset-v2.schema.json",
}
EDITABLE_ARTICLE_FIELDS = {
    "title", "excerpt", "summary", "published_at", "modified_at",
    "reading_time_minutes", "author_ids", "category_ids", "tag_ids",
    "topic_ids", "featured_media_id", "media_ids", "seo", "status",
    "locale",
}

class ContentError(ValueError):
    pass

class StrictSafeLoader(yaml.SafeLoader):
    yaml_implicit_resolvers = copy.deepcopy(yaml.SafeLoader.yaml_implicit_resolvers)

    def construct_mapping(self, node, deep=False):
        if not isinstance(node, yaml.MappingNode):
            raise ContentError("frontmatter mappings must use YAML mapping syntax")
        mapping = {}
        for key_node, value_node in node.value:
            if key_node.value == "<<":
                raise ContentError("YAML merge keys are forbidden")
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise ContentError("frontmatter mapping keys must be strings")
            if key in mapping:
                raise ContentError(f"duplicate YAML mapping key: {key}")
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping

for _resolver_key, _resolvers in list(StrictSafeLoader.yaml_implicit_resolvers.items()):
    StrictSafeLoader.yaml_implicit_resolvers[_resolver_key] = [
        (_tag, _regexp) for _tag, _regexp in _resolvers
        if _tag not in {"tag:yaml.org,2002:timestamp", "tag:yaml.org,2002:bool"}
    ]
StrictSafeLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool",
    re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"),
    list("tTfF"),
)

def _validate_yaml_values(value):
    if isinstance(value, float) and not math.isfinite(value):
        raise ContentError("non-finite YAML numbers are forbidden")
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ContentError("frontmatter mapping keys must be strings")
            _validate_yaml_values(item)
    elif isinstance(value, list):
        for item in value:
            _validate_yaml_values(item)

def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def parse_document(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_text(encoding="utf-8")
    if raw.startswith("\ufeff") or not raw.startswith("---\n"):
        raise ContentError(f"{path}: expected UTF-8 frontmatter beginning with ---")
    parts = raw.split("\n---\n", 1)
    if len(parts) != 2:
        raise ContentError(f"{path}: missing frontmatter closing delimiter")
    frontmatter = parts[0][4:]
    try:
        for token in yaml.scan(frontmatter):
            if isinstance(token, (yaml.tokens.AliasToken, yaml.tokens.AnchorToken, yaml.tokens.TagToken)):
                raise ContentError(f"{path}: YAML aliases, anchors, and explicit tags are forbidden")
        record = yaml.load(frontmatter, Loader=StrictSafeLoader)
    except (yaml.YAMLError, ValueError) as exc:
        raise ContentError(f"{path}: invalid safe YAML frontmatter: {exc}") from exc
    if not isinstance(record, dict):
        raise ContentError(f"{path}: frontmatter must be an object")
    _validate_yaml_values(record)
    body = parts[1][1:] if parts[1].startswith("\n") else parts[1]
    return record, body

def serialize_document(record: dict[str, Any], body: str) -> str:
    frontmatter = yaml.safe_dump(
        record, allow_unicode=True, sort_keys=False,
        default_flow_style=False, width=1000
    )
    document = "---\n" + frontmatter + "---\n"
    if not body.strip():
        return document
    return document + "\n" + body.rstrip() + "\n"

def load_schema_registry():
    registry = Registry()
    for filename in ("record-envelope-v1.schema.json", "record-envelope-v2.schema.json"):
        schema_path = SCHEMAS / filename
        if not schema_path.is_file():
            continue
        envelope = json.loads(schema_path.read_text(encoding="utf-8"))
        registry = registry.with_resource(envelope["$id"], Resource.from_contents(envelope))
    schemas = {kind: json.loads((SCHEMAS / filename).read_text(encoding="utf-8")) for kind, filename in SCHEMA_FILES.items()}
    for key, filename in VERSIONED_SCHEMA_FILES.items():
        schema_path = SCHEMAS / filename
        if schema_path.is_file():
            schemas[key] = json.loads(schema_path.read_text(encoding="utf-8"))
    return schemas, registry

def validate_record(record, path, schemas, registry):
    kind = record.get("type")
    schema = schemas.get((kind, record.get("schema_version")), schemas.get(kind))
    if schema is None:
        return []
    validator = Draft202012Validator(schema, registry=registry, format_checker=FormatChecker())
    return [f"{path}: {error.message} at {list(error.absolute_path)}" for error in validator.iter_errors(record)]

def record_files():
    paths = [path for path in CONTENT.rglob("*.md") if path.name.lower() != "readme.md"]
    if RELATIONSHIPS.exists():
        paths.extend(RELATIONSHIPS.rglob("*.md"))
    return sorted(paths)

def load_dataset():
    records, errors = {}, []
    for path in record_files():
        try:
            record, body = parse_document(path)
        except (OSError, ContentError) as exc:
            errors.append(str(exc)); continue
        identity = record.get("id")
        if not isinstance(identity, str) or not identity:
            errors.append(f"{path}: missing stable id"); continue
        if identity in records:
            errors.append(f"{path}: duplicate id {identity}; first seen at {records[identity][1]}"); continue
        records[identity] = (record, path, body)
    return records, errors

def reference_fields(record):
    refs = []
    for field in ("author_ids", "category_ids", "tag_ids", "topic_ids", "media_ids", "parent_ids"):
        refs.extend((field, value) for value in (record.get(field) or []))
    if record.get("type") == "placement":
        refs.extend(("placement.creative_ids", value) for value in (record.get("creative_ids") or []))
        refs.extend(("placement.campaign_ids", value) for value in (record.get("campaign_ids") or []))
    if record.get("type") == "menu":
        for item in record.get("items", []):
            if item.get("icon_id"):
                refs.append(("menu.icon_id", item["icon_id"]))
    if record.get("type") == "icon_map":
        for mapping in record.get("mappings", []):
            refs.append(("icon_map.icon_id", mapping.get("icon_id")))
    if record.get("type") == "theme":
        for token_value in record.get("token_values", []):
            refs.append(("theme.token_values.token_id", token_value.get("token_id")))
    if record.get("type") == "responsive_contract":
        refs.extend(("responsive_contract.breakpoint_ids", value) for value in (record.get("breakpoint_ids") or []))
        for rule in record.get("rules", []):
            refs.extend(("responsive_contract.rules.breakpoint_ids", value) for value in (rule.get("breakpoint_ids") or []))
    for field in ("featured_media_id", "profile_media_id", "parent_id", "thread_root_id", "commented_on_id"):
        if record.get(field): refs.append((field, record[field]))
    author_id = (record.get("author") or {}).get("author_id")
    if author_id: refs.append(("author.author_id", author_id))
    seo = record.get("seo") or {}
    for channel in ("open_graph", "twitter"):
        image_id = (seo.get(channel) or {}).get("image_id")
        if image_id: refs.append((f"seo.{channel}.image_id", image_id))
    if record.get("type") == "relationship":
        refs.extend((f"relationship.{side}", (record.get(side) or {}).get("id")) for side in ("from", "to"))
    return refs

def validate_references(record, records, path):
    errors = []
    prefixes = {
        "author_ids": "author:", "category_ids": "category:", "tag_ids": "tag:",
        "topic_ids": "topic:", "media_ids": "media_asset:", "featured_media_id": "media_asset:",
        "profile_media_id": "media_asset:", "seo.open_graph.image_id": "media_asset:",
        "seo.twitter.image_id": "media_asset:",
        "parent_id": "discussion_entry:", "thread_root_id": "discussion_entry:",
        "author.author_id": "author:", "menu.icon_id": "icon:", "icon_map.icon_id": "icon:",
        "theme.token_values.token_id": "design_token:",
        "responsive_contract.breakpoint_ids": "design_token:",
        "responsive_contract.rules.breakpoint_ids": "design_token:",
        "placement.creative_ids": "creative:", "placement.campaign_ids": "campaign:",
    }
    for field, target_id in reference_fields(record):
        target = records.get(target_id)
        if target is None:
            errors.append(f"{path}: unresolved {field} reference {target_id}"); continue
        prefix = prefixes.get(field)
        if prefix and not target_id.startswith(prefix):
            errors.append(f"{path}: {field} must reference {prefix} records, got {target_id}")
        if field.startswith("relationship."):
            expected = (record.get(field.split(".")[1]) or {}).get("type")
            if target[0].get("type") != expected:
                errors.append(f"{path}: relationship endpoint {target_id} has type {target[0].get('type')}, expected {expected}")
    for index, reference in enumerate(record.get("references", []) or []):
        if not isinstance(reference, dict):
            errors.append(f"{path}: references[{index}] must be an object")
            continue
        target_id = reference.get("target_id")
        target_type = reference.get("target_type")
        target = records.get(target_id)
        if target is None:
            errors.append(f"{path}: unresolved references[{index}] target {target_id}")
        elif target[0].get("type") != target_type:
            errors.append(
                f"{path}: references[{index}] target {target_id} has type {target[0].get('type')}, expected {target_type}"
            )
    return errors

def validate_body_links(body, records, path):
    errors = []
    target_types = {"tag": "tag", "category": "category", "article": "article", "media": "media_asset"}
    pattern = re.compile(r'\]\((phdnews://[^)\s]+)(?:\s+"[^"]*")?\)')
    for match in pattern.finditer(body or ""):
        destination = match.group(1)
        parsed = re.fullmatch(r"phdnews://([a-z][a-z0-9_-]*)/([A-Za-z0-9._-]+)(?:#[A-Za-z0-9._:-]+)?", destination)
        if not parsed:
            errors.append(f"{path}: malformed typed internal link {destination}")
            continue
        kind, suffix = parsed.groups()
        expected_type = target_types.get(kind)
        if expected_type is None:
            errors.append(f"{path}: unsupported typed internal link kind {kind!r}")
            continue
        target_id = f"{expected_type}:{suffix}"
        target = records.get(target_id)
        if target is None:
            errors.append(f"{path}: unresolved typed body link {target_id}")
        elif target[0].get("type") != expected_type:
            errors.append(f"{path}: typed body link {target_id} has type {target[0].get('type')}, expected {expected_type}")
    return errors

def validate_dataset(allow_unknown_types=False):
    schemas, registry = load_schema_registry()
    records, errors = load_dataset()
    for record, path, _body in records.values():
        kind = record.get("type")
        if kind not in schemas and not allow_unknown_types:
            errors.append(f"{path}: unsupported record type {kind!r}; add a versioned schema before import")
            continue
        errors.extend(validate_record(record, path, schemas, registry))
        errors.extend(validate_references(record, records, path))
        errors.extend(validate_body_links(_body, records, path))
        errors.extend(validate_markdown_body(_body, kind, path))
    return errors

def target_path(kind, suffix):
    folders = {"article": "articles", "discussion_entry": "discussions",
               "tag": "taxonomy/tags", "category": "taxonomy/categories", "topic": "taxonomy/topics",
               "design_token": "design/tokens", "theme": "design/themes",
               "responsive_contract": "design/responsive-contracts"}
    if kind not in folders: raise ContentError(f"unsupported create type: {kind}")
    return CONTENT / folders[kind] / f"{suffix}.md"

def check_candidate(record, path, body=""):
    schemas, registry = load_schema_registry()
    errors = validate_record(record, path, schemas, registry)
    records, load_errors = load_dataset()
    if load_errors: raise ContentError("dataset cannot be safely indexed:\n" + "\n".join(load_errors[:30]))
    if record["id"] in records: raise ContentError(f"duplicate stable id: {record['id']}")
    errors.extend(validate_references(record, records, path))
    errors.extend(validate_body_links(body, records, path))
    errors.extend(validate_markdown_body(body, record.get("type", ""), path))
    if errors: raise ContentError("\n".join(errors))

def write_new(record, body, path):
    validate_candidate(sys.modules[__name__], record, body, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists(): raise ContentError(f"refusing to overwrite existing file: {path}")
    path.write_text(serialize_document(record, body), encoding="utf-8", newline="\n")
    print(json.dumps({"id": record["id"], "path": str(path.relative_to(ROOT))}, ensure_ascii=False))

def read_input(value):
    raw = sys.stdin.read() if value == "-" else Path(value).read_text(encoding="utf-8")
    result = json.loads(raw)
    if not isinstance(result, dict): raise ContentError("input must be a JSON object")
    return result

def command_list(args):
    records, errors = load_dataset()
    if errors: raise ContentError("\n".join(errors[:30]))
    output = []
    for identity, (record, path, _body) in records.items():
        if args.type and record.get("type") != args.type: continue
        if args.tag_id and args.tag_id not in record.get("tag_ids", []): continue
        output.append({"id": identity, "type": record.get("type"), "title": record.get("title") or record.get("name"), "path": str(path.relative_to(ROOT))})
    print(json.dumps(output, ensure_ascii=False, indent=2))

def _searchable_text(value):
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return " ".join(
            f"{key} {_searchable_text(value[key])}"
            for key in sorted(value)
        )
    if isinstance(value, (list, tuple)):
        return " ".join(_searchable_text(item) for item in value)
    if value is None or isinstance(value, (bool, int, float)):
        return str(value)
    return ""


def command_search(args):
    query = args.query.strip().casefold()
    if not query:
        raise ContentError("search query cannot be empty")
    if args.page < 1:
        raise ContentError("page must be at least 1")
    if not 1 <= args.page_size <= 100:
        raise ContentError("page size must be between 1 and 100")

    records, errors = load_dataset()
    if errors:
        raise ContentError("\n".join(errors[:30]))

    terms = [term for term in query.split() if term]
    matches = []
    for identity, (record, path, body) in records.items():
        if args.type and record.get("type") != args.type:
            continue
        searchable = _searchable_text(record) + " " + (body or "")
        searchable = searchable.casefold()
        if all(term in searchable for term in terms):
            matches.append({
                "id": identity,
                "type": record.get("type"),
                "title": record.get("title") or record.get("name"),
                "path": str(path.relative_to(ROOT)),
            })

    matches.sort(key=lambda item: item["id"])
    total = len(matches)
    start = (args.page - 1) * args.page_size
    output = {
        "query": args.query.strip(),
        "type": args.type,
        "page": args.page,
        "page_size": args.page_size,
        "total": total,
        "total_pages": (total + args.page_size - 1) // args.page_size,
        "results": matches[start:start + args.page_size],
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))



def command_export(args):
    source_sha = args.source_sha
    if not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ContentError("source SHA must be a full lowercase 40-character Git commit SHA")
    try:
        actual_sha = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        dirty_inputs = subprocess.run(
            [
                "git", "status", "--porcelain", "--untracked-files=all", "--",
                "database/records", "database/relationships", "schemas/phdnews",
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ContentError(f"cannot resolve the checked-out source commit: {exc}") from exc
    if actual_sha != source_sha:
        raise ContentError(
            f"source SHA mismatch: requested {source_sha}, checked-out commit is {actual_sha}"
        )

    if dirty_inputs:
        raise ContentError(
            "canonical database inputs have uncommitted or untracked changes; export a clean pinned checkout"
        )

    validation_errors = validate_dataset()
    if validation_errors:
        raise ContentError("canonical database validation failed:\n" + "\n".join(validation_errors[:30]))

    records, load_errors = load_dataset()
    if load_errors:
        raise ContentError("canonical database cannot be exported:\n" + "\n".join(load_errors[:30]))

    exported_records = []
    schema_versions = set()
    body_grammar_versions = set()
    type_counts = {}
    for identity in sorted(records):
        record, path, body = records[identity]
        record_type = record.get("type")
        type_counts[record_type] = type_counts.get(record_type, 0) + 1
        schema_version = record.get("schema_version")
        if isinstance(record_type, str) and type(schema_version) is int:
            schema_versions.add((record_type, schema_version))
        grammar_version = record.get("body_grammar_version")
        if type(grammar_version) is int:
            body_grammar_versions.add(grammar_version)
        exported_records.append({
            "id": identity,
            "path": str(path.relative_to(ROOT)),
            "record": record,
            "body": body,
        })

    document = {
        "format": "phdnews-markdown-database-export",
        "format_version": 1,
        "source_commit_sha": source_sha,
        "record_count": len(exported_records),
        "record_type_counts": {key: type_counts[key] for key in sorted(type_counts)},
        "schema_versions": [
            {"record_type": record_type, "schema_version": version}
            for record_type, version in sorted(schema_versions)
        ],
        "body_grammar_versions": sorted(body_grammar_versions),
        "records": exported_records,
    }
    serialized = json.dumps(document, ensure_ascii=False, sort_keys=True, indent=2) + "\n"

    if args.output == "-":
        sys.stdout.write(serialized)
        return
    output_path = Path(args.output).expanduser().resolve()
    for source_root in (CONTENT.resolve(), RELATIONSHIPS.resolve()):
        if output_path == source_root or output_path.is_relative_to(source_root):
            raise ContentError("export output must not overwrite the canonical records or relationships")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(serialized, encoding="utf-8", newline="\n")



def command_show(args):
    records, errors = load_dataset()
    if errors: raise ContentError("\n".join(errors[:30]))
    if args.id not in records: raise ContentError(f"record not found: {args.id}")
    record, path, body = records[args.id]
    print(json.dumps({"record": record, "body": body, "path": str(path.relative_to(ROOT))}, ensure_ascii=False, indent=2))

def command_validate(args):
    errors = validate_dataset(allow_unknown_types=args.allow_unknown_types)
    if errors:
        print("\n".join(errors), file=sys.stderr); raise SystemExit(1)
    print("Clean database validation passed.")

def command_create_article(args):
    verify_write_context(sys.modules[__name__], args.expected_base_sha)
    payload = read_input(args.input)
    title, body = payload.get("title"), payload.get("body")
    if not isinstance(title, str) or not title.strip() or not isinstance(body, str) or not body.strip():
        raise ContentError("article input requires non-empty title and body")
    suffix = uuid.uuid4().hex
    record = {"id": f"article:{suffix}", "type": "article", "schema_version": 1,
              "body_grammar_version": 1, "title": title.strip(), "body_format": "markdown",
              "status": payload.get("status", "draft"),
              "provenance": {"origin": "editorial", "recorded_at": now()}}
    for field in EDITABLE_ARTICLE_FIELDS - {"title", "status"}:
        if field in payload: record[field] = payload[field]
    write_new(record, body, target_path("article", suffix))

def find_extraction_tag_candidate(name, slug=None):
    extraction_tags = ROOT / "content" / "taxonomies" / "tags"
    if not extraction_tags.exists():
        return None
    for path in sorted(extraction_tags.rglob("*.md")):
        try:
            record, _body = parse_document(path)
        except (OSError, ContentError) as exc:
            raise ContentError(f"cannot safely inspect extraction taxonomy record {path}: {exc}") from exc
        if record.get("type") != "tag":
            continue
        same_name = isinstance(record.get("name"), str) and record["name"].casefold() == name.casefold()
        same_slug = bool(slug) and record.get("slug") == slug
        if same_name or same_slug:
            return path
    return None

def command_create_tag(args):
    verify_write_context(sys.modules[__name__], args.expected_base_sha)
    name = args.name.strip()
    if not name: raise ContentError("tag name cannot be empty")
    records, errors = load_dataset()
    if errors: raise ContentError("\n".join(errors[:30]))
    matches = [r[0] for r in records.values() if r[0].get("type") == "tag" and r[0].get("name", "").casefold() == name.casefold()]
    if matches: raise ContentError(f"tag already exists; use stable ID {matches[0]['id']}")
    extraction_match = find_extraction_tag_candidate(name, args.slug)
    if extraction_match:
        raise ContentError(
            f"matching tag exists in uncurated extraction output at {extraction_match}; "
            "reconcile/import that source term instead of creating a duplicate"
        )
    suffix = uuid.uuid4().hex
    record = {"id": f"tag:{suffix}", "type": "tag", "schema_version": 1,
              "name": name, "provenance": {"origin": "editorial", "recorded_at": now()}}
    if args.slug: record["slug"] = args.slug
    write_new(record, "", target_path("tag", suffix))

def command_update_article(args):
    verify_write_context(sys.modules[__name__], args.expected_base_sha)
    records, errors = load_dataset()
    if errors: raise ContentError("\n".join(errors[:30]))
    if args.id not in records: raise ContentError(f"article not found: {args.id}")
    record, path, body = records[args.id]
    if record.get("type") != "article": raise ContentError(f"{args.id} is not an article")
    actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual_hash != args.expected_sha256:
        raise ContentError(f"stale update: expected {args.expected_sha256}, current {actual_hash}")
    payload = read_input(args.input)
    patch = payload.get("record", {})
    if not isinstance(patch, dict): raise ContentError("input.record must be an object")
    unknown = set(patch) - EDITABLE_ARTICLE_FIELDS
    if unknown: raise ContentError(f"fields are not editable: {', '.join(sorted(unknown))}")
    updated = dict(record); updated.update(patch); updated["modified_at"] = now()
    new_body = payload.get("body", body)
    if not isinstance(new_body, str): raise ContentError("input.body must be a string")
    validate_candidate(sys.modules[__name__], updated, new_body, path, existing_id=args.id)
    path.write_text(serialize_document(updated, new_body), encoding="utf-8", newline="\n")
    print(json.dumps({"id": args.id, "path": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}, ensure_ascii=False))

def command_reply(args):
    verify_write_context(sys.modules[__name__], args.expected_base_sha)
    payload = read_input(args.input)
    body = payload.get("body")
    if not isinstance(body, str) or not body.strip(): raise ContentError("reply input requires a non-empty body")
    records, errors = load_dataset()
    if errors: raise ContentError("\n".join(errors[:30]))
    parent = records.get(args.parent_id)
    if not parent or parent[0].get("type") != "discussion_entry": raise ContentError(f"parent discussion entry not found: {args.parent_id}")
    p = parent[0]; suffix = uuid.uuid4().hex
    display_name = payload.get("display_name")
    root_id = p.get("thread_root_id") or p["id"]
    record = {"id": f"discussion_entry:{suffix}", "type": "discussion_entry", "schema_version": 1,
              "permalink_key": suffix, "comment_type": "comment", "body_format": "markdown",
              "parent_id": p["id"], "parent_permalink_key": p.get("permalink_key"),
              "thread_root_id": root_id, "commented_on_id": p.get("commented_on_id"),
              "has_parent": True, "reply_count": 0, "moderation_status": "pending",
              "author": {"identity_status": "unresolved" if display_name else "not_exposed", "display_name": display_name},
              "provenance": {"origin": "editorial", "recorded_at": now()}}
    write_new(record, body, target_path("discussion_entry", suffix))

def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records-root", type=Path, default=CONTENT,
                        help="Record root; defaults to database/records")
    parser.add_argument("--relationships-root", type=Path, default=RELATIONSHIPS,
                        help="Relationship root; defaults to database/relationships")
    sub = parser.add_subparsers(dest="command", required=True)
    listing = sub.add_parser("list"); listing.add_argument("--type", choices=sorted(SCHEMA_FILES)); listing.add_argument("--tag-id"); listing.set_defaults(func=command_list)
    search = sub.add_parser("search"); search.add_argument("query"); search.add_argument("--type", choices=sorted(SCHEMA_FILES)); search.add_argument("--page", type=int, default=1); search.add_argument("--page-size", type=int, default=50); search.set_defaults(func=command_search)
    export = sub.add_parser("export"); export.add_argument("--source-sha", required=True); export.add_argument("--output", default="-"); export.set_defaults(func=command_export)
    show = sub.add_parser("show"); show.add_argument("id"); show.set_defaults(func=command_show)
    validate = sub.add_parser("validate"); validate.add_argument("--allow-unknown-types", action="store_true", help="Migration-only compatibility mode; never use for clean database acceptance"); validate.set_defaults(func=command_validate)
    article = sub.add_parser("create-article"); article.add_argument("--input", required=True); article.add_argument("--expected-base-sha", required=True); article.set_defaults(func=command_create_article)
    tag = sub.add_parser("create-tag"); tag.add_argument("--name", required=True); tag.add_argument("--slug"); tag.add_argument("--expected-base-sha", required=True); tag.set_defaults(func=command_create_tag)
    update = sub.add_parser("update-article"); update.add_argument("--id", required=True); update.add_argument("--expected-sha256", required=True); update.add_argument("--expected-base-sha", required=True); update.add_argument("--input", required=True); update.set_defaults(func=command_update_article)
    reply = sub.add_parser("reply"); reply.add_argument("--parent-id", required=True); reply.add_argument("--input", required=True); reply.add_argument("--expected-base-sha", required=True); reply.set_defaults(func=command_reply)
    add_write_commands(sub, sys.modules[__name__])
    return parser

def main():
    global CONTENT, RELATIONSHIPS
    args = build_parser().parse_args()
    CONTENT = args.records_root if args.records_root.is_absolute() else ROOT / args.records_root
    RELATIONSHIPS = args.relationships_root if args.relationships_root.is_absolute() else ROOT / args.relationships_root
    try: args.func(args)
    except (ContentError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr); return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
