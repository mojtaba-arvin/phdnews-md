# PhDNews Markdown document grammar v1

**Status:** Versioned proposed contract. Safe YAML frontmatter parsing/serialization, schema validation, and stable-ID body-link validation are implemented in the clean database CLI. Typed block directive parsing and the full conformance/round-trip suite remain required before production-scale canonicalization.

## 1. Document envelope

A canonical entity is one UTF-8 Markdown file with this structure:

1. YAML frontmatter begins at byte zero with a line containing exactly `---`.
2. Frontmatter ends at the next line containing exactly `---`.
3. The remainder is the document body: CommonMark prose plus zero or more typed block directives.
4. The frontmatter `type` selects the entity schema. `schema_version` selects its version.
5. The body uses `body_grammar_version: 1` when typed directives are present.

Example:

~~~markdown
---
id: article:01JEXAMPLE
type: article
schema_version: 1
body_grammar_version: 1
status: published
title: Example story
body_format: markdown
provenance:
  origin: editorial
  recorded_at: "2026-12-14T00:00:00Z"
---

# Example story

Editorial prose.

::: image
media_id: media_asset:01JIMAGE
alt: Descriptive alternative text
caption: Optional caption
:::
~~~

## 2. YAML frontmatter subset

Use YAML 1.2 with the following safe, deterministic subset:

- UTF-8, no byte-order mark, LF line endings.
- Mapping keys are unique strings. Duplicate keys are a parse error.
- Allowed values are strings, booleans, finite numbers, null, arrays, and mappings.
- Timestamps and identifiers are quoted strings; do not rely on YAML implicit timestamp or numeric coercion.
- YAML anchors, aliases, custom tags, merge keys, executable constructors, and non-finite numbers are forbidden.
- Unknown top-level fields are rejected by the selected entity schema. Preserve genuinely unmapped source values only under a namespaced `extensions` key or an explicitly defined `legacy` projection.
- The frontmatter is metadata only. The Markdown body is not copied into a frontmatter `body` field.

## 3. Typed block directives

A directive is a block-level structure embedded in the body. It is data, never executable code.

~~~text
directive-open = line-start ":::" block-type newline
directive-props = YAML mapping lines
directive-close = line containing exactly ":::" 
~~~

The block type must be one of the types in `schemas/phdnews/block-v1.schema.json`:

- `image`
- `quote`
- `table`
- `embed`
- `faq`
- `related_content`
- `subscription`
- `source`
- `form`
- `gallery`
- `legacy_html`

The lines between the opening and closing delimiters are a YAML mapping called `props`. The parser converts a directive to:

~~~json
{
  "block_type": "image",
  "version": 1,
  "props": {
    "media_id": "media_asset:01JIMAGE",
    "alt": "Descriptive alternative text"
  }
}
~~~

Rules:

- Every directive has exactly one opening line and one closing line.
- Directives cannot be nested in grammar v1. Ordered nested structures belong in validated arrays inside `props`.
- A directive must have a non-empty block type and a mapping-valued props document; empty props are permitted only when that block schema allows them.
- Unknown block types, duplicate props keys, malformed YAML, missing closing delimiters, or schema-invalid props are errors.
- A body line beginning with the literal delimiter can be written as `\\:::`; the parser treats it as literal text `:::`.
- A literal `:::` inside a YAML quoted string or indented block scalar is data, not a closing delimiter.
- Preserve directive order exactly. Do not sort blocks or array items.
- The renderer resolves stable IDs and applies its own output escaping. It must not execute JavaScript, JSX, shell commands, templates, or arbitrary expressions from block props.

## 4. Legacy HTML and untrusted content

Legacy HTML is retained unchanged under `migration/` as source evidence. It must not be copied into clean canonical record bodies. A `legacy_html` block with `trust: untrusted` is permitted only as an explicitly reviewed temporary compatibility record; it is not permission to render unsanitized markup. Prefer deterministic semantic HTML-to-Markdown conversion with a loss/exception ledger.

User-generated discussion bodies and imported HTML are untrusted regardless of their storage format.

## 5. Identity, paths, and relationships

- The immutable frontmatter `id` is the canonical identity. Slugs, titles, permalink keys, URLs, and filenames are not primary IDs.
- The filename is the opaque ID suffix plus `.md`, not a mutable title or slug. Example: `database/records/articles/01JEXAMPLE.md` has `id: article:01JEXAMPLE`.
- Frontmatter references use stable IDs and an expected target type. Markdown body links to canonical records use the renderer-neutral URI scheme `phdnews://tag/<id-suffix>`, `phdnews://category/<id-suffix>`, `phdnews://article/<id-suffix>`, or `phdnews://media/<id-suffix>`. The validator resolves each target and verifies its entity type. External HTTP/HTTPS links and local fragment anchors remain ordinary Markdown links.
- Ordered or many-to-many relationships use dedicated relationship records with explicit `from`, `to`, `relationship_type`, and `position`.
- Unknown author identity remains unknown. Display names and profile fields are not join keys.

## 6. Canonical repository layout

~~~text
database/
  records/
    articles/
    pages/
    authors/
    discussions/
    documents/
    taxonomy/
      categories/
      tags/
      topics/
    media/
    presentation/
    navigation/
    advertising/
    design/
    site/
  relationships/
    content/
    taxonomy/
    navigation/
    media/
    presentation/
    advertising/
migration/
  inventory/
  snapshots/
  intermediate/
  manifests/
  mappings/
  reconciliation/
  exceptions/
  reports/
schemas/
generated/                 # disposable projections; never canonical
assets/                    # content-addressed binaries or verified pointers
~~~

The top-level `content/` and `relationships/` directories are preserved extraction/migration outputs, not the clean canonical store. A record enters `database/records/` only after a deterministic import, schema validation, duplicate review, and source disposition. Generated projections are disposable and must be reproducible from the clean database.
## 7. Versioning and deterministic serialization

Keep these versions separate:

- `schema_version`: frontmatter/entity contract.
- `body_grammar_version`: Markdown/directive grammar.
- `block.version`: a typed block's props contract.
- Component definition version: renderer contract.
- Generator version: derived projection implementation.
- Mapping-rule version: source-to-target transformation.

A parser/serializer pair must preserve prose, block order, explicit null/empty distinctions, and source provenance. Canonical serialization uses stable frontmatter key order, deterministic YAML quoting, LF endings, and byte-identical output for unchanged input. Repeated parse/serialize cycles must be idempotent.

## 8. Validation status

The v1 JSON Schemas define the common envelope, article, discussion-entry, relationship, and typed-block contracts. Safe frontmatter parsing, YAML serialization, schema validation, and typed body-link resolution are implemented. Typed block directive parsing, schema coverage for every clean entity family, comprehensive YAML/directive conformance fixtures, round-trip tests, and migration fixtures remain required. ADR-004 remains Proposed until those tests pass.
