"""Safe, minimal renderers for non-editorial PhDNews record families."""
from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path, PurePosixPath
from urllib.parse import quote

try:
    from scripts import media_asset_manifest
except ModuleNotFoundError:
    import media_asset_manifest


ICON_FONT_MEDIA_ID = "media_asset:remote-774ceb4f509498863c76"


def esc(value) -> str:
    return html.escape(str(value if value is not None else ""))


def json_value(value) -> str:
    return html.escape(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2))


def git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def _repo_file(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise ValueError(f"invalid local icon-font path: {relative!r}")
    base = root.resolve()
    path = (base / relative).resolve(strict=True)
    path.relative_to(base)
    if not path.is_file():
        raise ValueError(f"icon-font asset is not a file: {relative}")
    return path


def copy_icon_font(root: Path, out: Path, records: dict, warnings: list[str]) -> dict:
    """Copy the icon font only when the exact upstream MIT source and glyph map verify."""
    context = {"font_ready": False, "valid_icons": set(), "semantic_keys": {}}
    try:
        manifest_path = _repo_file(root, "migration/assets/legacy/phdnews-m/preview-icon-font-manifest.json")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        source = manifest["source"]
        local = manifest["local"]
        if source.get("repository") != "phdnews/m" or source.get("license_name") != "MIT":
            raise ValueError("unexpected icon-font source or license")
        if source.get("woff2_path") != "docs/f/ico-v1/ico.woff2" or source.get("ttf_path") != "docs/f/ico-v1/ico.ttf":
            raise ValueError("unexpected upstream icon-font asset paths")
        media_entry = records.get(ICON_FONT_MEDIA_ID)
        if not media_entry or media_entry[0].get("type") != "media_asset":
            raise ValueError("pinned icon-font media record is missing")
        media = media_entry[0]
        provenance = media_asset_manifest.media_source_provenance(root, ICON_FONT_MEDIA_ID, media)
        legacy = provenance.get("legacy") or {}
        if legacy.get("source_repository") != source["repository"] or legacy.get("source_commit") != source["commit"]:
            raise ValueError("icon-font media provenance does not match the pinned upstream commit")
        build_inputs = media_asset_manifest.media_build_inputs(root, ICON_FONT_MEDIA_ID, media)
        if build_inputs.get("primary_path") != "migration/assets/legacy/phdnews-m/docs/f/ico-v1/ico.eot":
            raise ValueError("icon-font media build input changed; review the migration manifest")
        license_path = _repo_file(root, local["license_path"])
        license_text = license_path.read_text(encoding="utf-8")
        if "MIT License" not in license_text or source.get("license_copyright") not in license_text:
            raise ValueError("pinned upstream MIT license content does not match")
        if hashlib.sha256(license_path.read_bytes()).hexdigest() != source.get("license_sha256"):
            raise ValueError("pinned upstream MIT license digest mismatch")
        woff2 = _repo_file(root, local["woff2_path"])
        ttf = _repo_file(root, local["ttf_path"])
        woff2_data = woff2.read_bytes()
        ttf_data = ttf.read_bytes()
        if git_blob_sha1(woff2_data) != source.get("woff2_git_blob_sha1"):
            raise ValueError("icon-font WOFF2 Git blob digest mismatch")
        if git_blob_sha1(ttf_data) != source.get("ttf_git_blob_sha1"):
            raise ValueError("icon-font TTF Git blob digest mismatch")

        from fontTools.ttLib import TTFont
        font = TTFont(str(ttf), lazy=True)
        try:
            cmap = font.getBestCmap() or {}
        finally:
            font.close()

        semantic_keys = defaultdict(list)
        for entry, _path, _body in records.values():
            if entry.get("type") != "icon_map":
                continue
            for mapping in entry.get("mappings") or []:
                icon_id = mapping.get("icon_id")
                if icon_id in records and records[icon_id][0].get("type") == "icon":
                    semantic_keys[icon_id].append(str(mapping.get("semantic_key") or ""))

        valid_icons = set()
        for identity, entry in records.items():
            icon = entry[0]
            if icon.get("type") != "icon":
                continue
            glyph = icon.get("glyph")
            codepoint = ((icon.get("legacy") or {}).get("codepoint") or "").strip()
            match = re.fullmatch(r"\\([0-9a-fA-F]{4,6})", codepoint)
            if not isinstance(glyph, str) or len(glyph) != 1 or not match:
                warnings.append(f"{identity}: icon glyph or recorded codepoint is missing/invalid")
                continue
            numeric = int(match.group(1), 16)
            if ord(glyph) != numeric:
                warnings.append(f"{identity}: glyph character does not match recorded codepoint {codepoint}")
                continue
            if numeric not in cmap:
                warnings.append(f"{identity}: codepoint {codepoint} is absent from the pinned local font cmap")
                continue
            valid_icons.add(identity)

        target = out / "assets/fonts/phdnews-icons"
        target.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(woff2, target / "ico.woff2")
        shutil.copyfile(license_path, target / "LICENSE")
        context = {
            "font_ready": True,
            "valid_icons": valid_icons,
            "semantic_keys": {key: sorted(set(value for value in values if value)) for key, values in semantic_keys.items()},
            "license_name": "MIT",
            "source_commit": source["commit"],
        }
        if media.get("rights", {}).get("permission_status") not in {"verified", "not_applicable"}:
            warnings.append(
                f"{ICON_FONT_MEDIA_ID}: database rights metadata remains unknown; preview uses only the separately pinned, digest-verified MIT-licensed upstream icon font"
            )
        return context
    except Exception as exc:
        warnings.append(f"PhDNews icon font omitted: {exc}")
        return context


def _record_link(identity, records, current, route, rel, title, warnings, label):
    entry = records.get(identity)
    if not entry:
        warnings.append(f"{label}: unresolved record reference {identity}")
        return f'<span class="broken-reference">{esc(identity)} (unresolved)</span>'
    try:
        href = rel(current, route(entry[0]))
    except Exception as exc:
        warnings.append(f"{label}: record reference cannot be routed {identity}: {exc}")
        return f'<span class="broken-reference">{esc(identity)} (unavailable)</span>'
    return f'<a href="{esc(href)}">{esc(title(entry[0]))}</a>'


def _icon_markup(icon_id, records, icon_context, warnings, label):
    entry = records.get(icon_id)
    if not entry or entry[0].get("type") != "icon":
        warnings.append(f"{label}: icon reference is missing: {icon_id}")
        return f'<span class="broken-reference">{esc(icon_id)} (missing icon)</span>'
    icon = entry[0]
    glyph = icon.get("glyph") or ""
    codepoint = (icon.get("legacy") or {}).get("codepoint") or "unmapped"
    if icon_context.get("font_ready") and icon_id in icon_context.get("valid_icons", set()):
        return f'<span class="phdnews-icon" aria-hidden="true">{esc(glyph)}</span>'
    warnings.append(f"{label}: icon glyph is not displayable from the verified local font: {icon_id}")
    return f'<span class="icon-glyph-unavailable" aria-hidden="true">{esc(glyph or "?")}</span><code>{esc(codepoint)}</code>'


def _endpoint(record, key, records, current, route, rel, title, warnings, label):
    endpoint = record.get(key) or {}
    identity = endpoint.get("id")
    expected_type = endpoint.get("type")
    entry = records.get(identity)
    if not identity or not entry:
        warnings.append(f"{label}: unresolved {key} endpoint {identity or '(missing id)'}")
        return f'<span class="broken-reference">{esc(identity or "(missing id)")}</span>'
    if expected_type and entry[0].get("type") != expected_type:
        warnings.append(f"{label}: {key} endpoint type mismatch for {identity}")
        return f'<span class="broken-reference">{esc(identity)} (type mismatch)</span>'
    return _record_link(identity, records, current, route, rel, title, warnings, label)


def _render_menu(record, identity, current, records, route, rel, title, safe_link, icon_context, warnings):
    items = list(record.get("items") or [])
    by_id = {}
    original = {}
    for index, item in enumerate(items):
        item_id = item.get("id")
        if not item_id:
            warnings.append(f"{identity}: menu item at position {index} has no id")
            continue
        if item_id in by_id:
            warnings.append(f"{identity}: duplicate menu item id {item_id}")
        by_id[item_id] = item
        original[item_id] = index

    children = defaultdict(list)
    roots = []
    for item in items:
        item_id = item.get("id")
        if not item_id:
            continue
        parent = item.get("parent_id")
        if parent and parent in by_id:
            children[parent].append(item)
        else:
            if parent:
                warnings.append(f"{identity}: menu item {item_id} has missing parent {parent}; shown at root")
            roots.append(item)

    def order(item):
        return (int(item.get("position") or 0), original.get(item.get("id"), 0), str(item.get("id") or ""))

    for values in children.values():
        values.sort(key=order)
    roots.sort(key=order)
    visited = set()

    def render_item(item, ancestors):
        item_id = str(item.get("id") or "(missing id)")
        if item_id in ancestors:
            warnings.append(f"{identity}: menu hierarchy cycle at {item_id}")
            return f'<li class="warning">{esc(item_id)} · hierarchy cycle</li>'
        visited.add(item_id)
        label = str(item.get("label") or item_id)
        icon_id = item.get("icon_id")
        icon = _icon_markup(icon_id, records, icon_context, warnings, identity) if icon_id else ""
        destination = item.get("destination") or {}
        destination_html = ""
        kind = destination.get("kind")
        if kind == "internal":
            target_id = destination.get("target_id")
            target_type = destination.get("target_type")
            target = records.get(target_id)
            if target and target[0].get("type") == target_type:
                href = rel(current, route(target[0]))
                anchor = destination.get("anchor")
                if anchor:
                    if re.fullmatch(r"[^\s<>\"'#?&]+", str(anchor)):
                        href += "#" + quote(str(anchor), safe="-._~:")
                    else:
                        warnings.append(f"{identity}: unsafe internal anchor on {item_id}")
                destination_html = f'<a href="{esc(href)}">{esc(label)}</a>'
            else:
                warnings.append(f"{identity}: unresolved or mismatched menu destination {target_id}")
                destination_html = f'<span class="broken-reference">{esc(label)} → {esc(target_id or "(missing target)")}</span>'
        elif kind == "external":
            destination_html = safe_link(destination.get("url", ""), label, warnings, identity)
        elif item.get("action"):
            destination_html = f'<span class="menu-action">{esc(label)}</span>'
        elif (item.get("visibility") or {}).get("state") == "commented_out":
            destination_html = f'<span class="menu-commented-out">{esc(label)}</span>'
        else:
            warnings.append(f"{identity}: menu item {item_id} has no renderable destination or action")
            destination_html = f'<span class="broken-reference">{esc(label)} (no destination)</span>'

        visibility = (item.get("visibility") or {}).get("state") or "unspecified"
        aria = item.get("accessibility_label") or label
        action = item.get("action")
        action_html = ""
        if action:
            action_refs = []
            for field in ("setting_id", "target_id"):
                if action.get(field):
                    action_refs.append(_record_link(action[field], records, current, route, rel, title, warnings, identity))
            for media_id in action.get("media_ids") or []:
                action_refs.append(_record_link(media_id, records, current, route, rel, title, warnings, identity))
            refs_html = f'<small>References: {", ".join(action_refs)}</small>' if action_refs else ""
            action_html = f'<small class="menu-action-meta">Action (not executed): {esc(action.get("kind") or "unspecified")} · <code>{json_value(action)}</code></small>{refs_html}'
        children_html = "".join(render_item(child, ancestors | {item_id}) for child in children.get(item_id, []))
        nested = f"<ul>{children_html}</ul>" if children_html else ""
        item_class = "menu-item menu-commented-out" if visibility == "commented_out" else "menu-item"
        return (
            f'<li class="{item_class}" data-visibility="{esc(visibility)}" aria-label="{esc(aria)}">'
            f'{icon}{destination_html}<small>visibility: {esc(visibility)} · position: {esc(item.get("position", ""))}</small>'
            f'{action_html}{nested}</li>'
        )

    rendered = [render_item(item, set()) for item in roots]
    for item in sorted(items, key=order):
        if item.get("id") and item["id"] not in visited:
            warnings.append(f"{identity}: orphaned/cyclic menu item {item['id']} shown separately")
            rendered.append(render_item(item, set()))
    locale = record.get("locale") or "und"
    return (
        f'<section class="menu-preview"><h2>{esc(record.get("name") or "Menu items")}</h2>'
        f'<p>Location: <code>{esc(record.get("location") or "unspecified")}</code> · Locale: <bdi dir="ltr">{esc(locale)}</bdi> · {len(items)} items</p>'
        f'<ul class="menu-tree">{"".join(rendered)}</ul></section>'
    )


def render_special_record(record, identity, current, records, route, rel, title, safe_link, icon_context, warnings, root=None):
    kind = record.get("type")
    if kind == "menu":
        return _render_menu(record, identity, current, records, route, rel, title, safe_link, icon_context, warnings)
    if kind == "icon":
        legacy = record.get("legacy") or {}
        semantics = icon_context.get("semantic_keys", {}).get(identity, [])
        glyph = _icon_markup(identity, records, icon_context, warnings, identity)
        codepoint = legacy.get("codepoint") or "unmapped"
        return (
            f'<section class="icon-preview"><div class="icon-preview-sample">{glyph}</div>'
            f'<h2>{esc(record.get("name") or identity)}</h2><p>Source kind: <code>{esc(record.get("source_kind"))}</code></p>'
            f'<p>Codepoint: <code>{esc(codepoint)}</code> · CSS class: <code>{esc(legacy.get("css_class") or "none")}</code></p>'
            f'<p>Source occurrences: {esc(legacy.get("source_occurrences", "unknown"))}</p>'
            f'<p>Semantic mappings: {esc(", ".join(semantics) if semantics else "none")}</p>'
            f'<p>Font license: {esc(icon_context.get("license_name") or "not verified")}</p></section>'
        )
    if kind == "icon_map":
        rows = []
        for mapping in record.get("mappings") or []:
            icon_id = mapping.get("icon_id")
            rows.append(
                f'<tr><td><code>{esc(mapping.get("semantic_key"))}</code></td>'
                f'<td>{_record_link(icon_id, records, current, route, rel, title, warnings, identity)}</td>'
                f'<td>{_icon_markup(icon_id, records, icon_context, warnings, identity)}</td>'
                f'<td>{esc(mapping.get("context", ""))}</td></tr>'
            )
        return '<section><h2>Semantic icon mappings</h2><table><thead><tr><th>Semantic key</th><th>Icon</th><th>Glyph</th><th>Context</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></section>"
    if kind == "page_definition":
        components = list(record.get("component_instances") or [])
        components.sort(key=lambda item: (str(item.get("region") or ""), int(item.get("position") or 0), str(item.get("component_id") or "")))
        rows = []
        for item in components:
            component_id = item.get("component_id")
            rows.append(
                f'<tr><td>{_record_link(component_id, records, current, route, rel, title, warnings, identity)}</td>'
                f'<td>{esc(item.get("region"))}</td><td>{esc(item.get("position"))}</td>'
                f'<td><pre><code>{json_value(item.get("props") or {})}</code></pre></td>'
                f'<td><pre><code>{json_value(item.get("visibility") or {})}</code></pre></td></tr>'
            )
        component_table = (
            '<table><thead><tr><th>Component</th><th>Region</th><th>Position</th><th>Props</th><th>Visibility</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>"
            if rows else '<p class="placeholder">No component instances are declared in this page definition.</p>'
        )
        return (
            f'<section><h2>Page definition</h2><p>Route: <code dir="ltr">{esc(record.get("route") or record.get("route_pattern") or "unspecified")}</code></p>'
            f'<p>Status: {esc(record.get("status") or "unspecified")} · Locale: <bdi dir="ltr">{esc(record.get("locale") or "und")}</bdi></p>'
            f'<p>Layout: <code>{esc(record.get("layout_id") or "none")}</code> · Template: <code>{esc(record.get("template_id") or "none")}</code></p>'
            f'<h3>Component instances ({len(components)})</h3>{component_table}'
            f'<h3>Data binding</h3><pre><code>{json_value(record.get("data_binding") or {})}</code></pre>'
            f'<h3>SEO metadata</h3><pre><code>{json_value(record.get("seo") or {})}</code></pre></section>'
        )
    if kind == "component_definition":
        return (
            f'<section><h2>Component declaration</h2><p>Renderer key: <code>{esc(record.get("renderer_key"))}</code> · Version: {esc(record.get("component_version"))}</p>'
            f'<p>Category: {esc(record.get("category") or "unspecified")}</p><p>{esc(record.get("description") or "")}</p>'
            f'<h3>Props schema</h3><pre><code>{json_value(record.get("props_schema") or {})}</code></pre>'
            f'<h3>Default props</h3><pre><code>{json_value(record.get("default_props") or {})}</code></pre>'
            f'<h3>Slots</h3><pre><code>{json_value(record.get("slots") or [])}</code></pre>'
            f'<h3>Accessibility requirements</h3><pre><code>{json_value(record.get("accessibility_requirements") or [])}</code></pre></section>'
        )
    if kind == "design_token":
        return (
            f'<section><h2>Design token</h2><p><code>{esc(record.get("token_name"))}</code></p>'
            f'<p>Category: {esc(record.get("category"))} · Value type: {esc(record.get("value_type") or "unspecified")}</p>'
            f'<pre><code>{json_value(record.get("value"))}</code></pre><p>{esc(record.get("description") or "")}</p>'
            f'<p>Source selector: <code>{esc(record.get("source_selector") or "unspecified")}</code></p></section>'
        )
    if kind == "theme":
        rows = []
        for item in record.get("token_values") or []:
            token_id = item.get("token_id")
            rows.append(f'<tr><td>{_record_link(token_id, records, current, route, rel, title, warnings, identity)}</td><td><code>{esc(item.get("value"))}</code></td></tr>')
        return (
            f'<section><h2>Theme</h2><p>Mode: {esc(record.get("mode") or "unknown")}</p>'
            f'<table><thead><tr><th>Design token</th><th>Theme value</th></tr></thead><tbody>{"".join(rows)}</tbody></table></section>'
        )
    if kind == "responsive_contract":
        breakpoints = [
            _record_link(item, records, current, route, rel, title, warnings, identity)
            for item in record.get("breakpoint_ids") or []
        ]
        rules = []
        for item in record.get("rules") or []:
            refs = ", ".join(item.get("breakpoint_ids") or [])
            rules.append(
                f'<tr><td><code>{esc(item.get("id"))}</code></td><td>{esc(item.get("state"))}</td>'
                f'<td>{esc(item.get("query"))}</td><td><code>{esc(item.get("source_path"))}:{esc(item.get("line_start"))}-{esc(item.get("line_end", item.get("line_start")))}</code></td>'
                f'<td>{esc(item.get("description") or "")}</td><td><code>{esc(refs)}</code></td></tr>'
            )
        return (
            f'<section><h2>Responsive contract</h2><p>Scope: {esc(record.get("scope"))}</p>'
            f'<p>Breakpoints: {", ".join(breakpoints) if breakpoints else "none"}</p>'
            f'<table><thead><tr><th>Rule</th><th>State</th><th>Observed behavior</th><th>Source</th><th>Description</th><th>Breakpoint ids</th></tr></thead><tbody>{"".join(rules)}</tbody></table></section>'
        )
    if kind == "site_setting":
        value = record.get("value")
        value_type = record.get("value_type")
        value_html = f'<pre><code>{json_value(value)}</code></pre>'
        return (
            f'<section><h2>Site setting</h2><p>Key: <code>{esc(record.get("key"))}</code></p>'
            f'<p>Type: {esc(value_type)} · Scope: {esc(record.get("scope") or "unknown")} · Status: {esc(record.get("status") or "unknown")}</p>'
            f'<h3>Stored value (escaped, never executed)</h3>{value_html}</section>'
        )
    if kind == "creative":
        media = [
            f'<li>{_record_link(media_id, records, current, route, rel, title, warnings, identity)}</li>'
            for media_id in record.get("media_ids") or []
        ]
        destination = ""
        if record.get("destination_url"):
            destination_url = str(record["destination_url"])
            if destination_url.startswith("/") and not destination_url.startswith("//"):
                destination = f'<p>Legacy route (not linked to the production site): <code dir="ltr">{esc(destination_url)}</code></p>'
            else:
                destination = f'<p>Destination: {safe_link(destination_url, destination_url, warnings, identity)}</p>'
        legacy_html = ""
        if record.get("html"):
            legacy_html = f'<h3>Untrusted HTML (escaped source)</h3><pre><code>{esc(record["html"])}</code></pre>'
            warnings.append(f"{identity}: creative HTML is displayed as escaped source; scripts and markup are not executed")
        return (
            f'<section><h2>Advertising creative · metadata only</h2><p>Kind: {esc(record.get("creative_kind"))}</p>'
            f'<p>{esc(record.get("text") or record.get("alt_text") or "")}</p>{destination}'
            f'<h3>Media references</h3><ul>{"".join(media) if media else "<li>none</li>"}</ul>{legacy_html}</section>'
        )
    if kind == "placement":
        creatives = [_record_link(x, records, current, route, rel, title, warnings, identity) for x in record.get("creative_ids") or []]
        campaigns = [_record_link(x, records, current, route, rel, title, warnings, identity) for x in record.get("campaign_ids") or []]
        return (
            f'<section><h2>Advertising placement · metadata only</h2><p>Slot: <code>{esc(record.get("slot_key"))}</code> · Status: {esc(record.get("status"))} · Position: {esc(record.get("position", "unspecified"))}</p>'
            f'<h3>Page scope</h3><pre><code>{json_value(record.get("page_scope") or {})}</code></pre>'
            f'<h3>Visibility conditions</h3><pre><code>{json_value(record.get("visibility_conditions") or {})}</code></pre>'
            f'<h3>Creatives</h3><ul>{"".join(f"<li>{x}</li>" for x in creatives) if creatives else "<li>none</li>"}</ul>'
            f'<h3>Campaigns</h3><ul>{"".join(f"<li>{x}</li>" for x in campaigns) if campaigns else "<li>none</li>"}</ul></section>'
        )
    if kind == "relationship":
        return (
            f'<section><h2>Typed relationship</h2><p>Relationship type: <code>{esc(record.get("relationship_type"))}</code></p>'
            f'<p>From: {_endpoint(record, "from", records, current, route, rel, title, warnings, identity)}</p>'
            f'<p>To: {_endpoint(record, "to", records, current, route, rel, title, warnings, identity)}</p>'
            f'<p>Role: <code>{esc(record.get("role") or "unspecified")}</code> · Position: {esc(record.get("position", "unspecified"))}</p>'
            f'<h3>Relationship metadata</h3><pre><code>{json_value(record.get("relationship_metadata") or {})}</code></pre></section>'
        )
    if kind == "media_asset":
        build_input_status = "available" if root and media_asset_manifest.media_build_inputs(root, identity, record).get("primary_path") else "not available"
        return (
            f'<section><h2>Media asset · metadata</h2><p>Media type: {esc(record.get("media_type") or "unknown")} · MIME: <code>{esc(record.get("mime_type") or "unknown")}</code></p>'
            f'<p>Local build input: <code>{esc(build_input_status)}</code> (not a public URL)</p>'
            f'<p>Alt text: {esc(record.get("alt_text") or "not provided")}</p><p>Caption: {esc(record.get("caption") or "not provided")}</p>'
            f'<p>Size: {esc(record.get("byte_size") or "unknown")} bytes · Rights: <code>{esc((record.get("rights") or {}).get("permission_status") or "unknown")}</code></p>'
            f'<p>Public source URL: {safe_link(record.get("source_url") or "", record.get("source_url") or "not provided", warnings, identity) if record.get("source_url") else "not provided"}</p></section>'
        )
    if kind in {"advertiser", "campaign", "source_record", "migration_exception"}:
        return f'<section><h2>{esc(kind.replace("_", " ").title())} · generic record inspector</h2><pre><code>{json_value(record)}</code></pre></section>'
    return f'<section><h2>{esc(kind or "unknown")} · generic record inspector</h2><pre><code>{json_value(record)}</code></pre></section>'


def _summary(record):
    kind = record.get("type")
    if kind == "menu":
        return f'{record.get("location", "location unspecified")} · {len(record.get("items") or [])} items'
    if kind == "icon":
        return f'{(record.get("legacy") or {}).get("codepoint", "unmapped")} · {(record.get("legacy") or {}).get("source_occurrences", "unknown")} source occurrences'
    if kind == "icon_map":
        return f'{len(record.get("mappings") or [])} semantic mappings'
    if kind == "media_asset":
        rights = (record.get("rights") or {}).get("permission_status") or "unknown rights"
        return f'{record.get("media_type", "media")} · {rights} · {record.get("byte_size", "unknown")} bytes'
    if kind == "component_definition":
        return f'{record.get("renderer_key", "component")} · version {record.get("component_version", "unknown")}'
    if kind == "design_token":
        return f'{record.get("category", "other")} · {record.get("value", "")}'
    if kind == "relationship":
        return f'{record.get("relationship_type", "relationship")} · {(record.get("from") or {}).get("id", "?")} → {(record.get("to") or {}).get("id", "?")}'
    if kind == "page_definition":
        return f'route: {record.get("route") or record.get("route_pattern") or "unspecified"} · {len(record.get("component_instances") or [])} components'
    if kind == "site_setting":
        return f'{record.get("key", "setting")} · {record.get("scope", "unknown")} · {record.get("value", "")}'
    if kind == "placement":
        return f'{record.get("slot_key", "slot")} · {record.get("status", "unknown")}'
    if kind == "creative":
        return f'{record.get("creative_kind", "creative")} · {len(record.get("media_ids") or [])} media references'
    if kind == "responsive_contract":
        return f'{record.get("scope", "scope unspecified")} · {len(record.get("rules") or [])} rules'
    if kind == "theme":
        return f'{record.get("mode", "unknown")} · {len(record.get("token_values") or [])} token values'
    return str(record.get("description") or record.get("summary") or record.get("excerpt") or "")


def render_family_index(family, entries, current, records, route, rel, title, icon_context, warnings):
    items = []
    for identity, record in entries:
        href = rel(current, route(record))
        locale = record.get("locale") or "und"
        glyph = _icon_markup(identity, records, icon_context, warnings, identity) if record.get("type") == "icon" else ""
        summary = _summary(record)
        items.append(
            f'<li class="record-card">{glyph}<a href="{esc(href)}">{esc(title(record))}</a>'
            f'<span class="status">{esc(record.get("status") or "unspecified")}</span>'
            f'<small><bdi dir="ltr">{esc(identity)}</bdi> · <bdi dir="ltr">{esc(locale)}</bdi></small>'
            f'<p>{esc(summary[:360])}</p></li>'
        )
    body = f'<h1>{esc(family.replace("-", " ").title())}</h1><p>{len(entries)} records</p><ul class="family-records">{"".join(items)}</ul>'
    return body
