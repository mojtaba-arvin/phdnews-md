# Canonical Markdown storage contract

**Status:** The accepted canonical dataset validates 1,043 typed records with zero schema errors, zero dangling references, and zero body-link errors in the latest committed acceptance report. Overall acceptance remains `passed_with_documented_exceptions`: source identity and downstream performance evidence remain unresolved. This document is the normative storage contract for canonical serialization, IDs, references, and provenance; it does not claim that every upstream source field has been reconciled. The accepted author-identity exception is tracked by closed Issue #427; do not join by display name or invent numeric IDs.

## Record format

Each record is a UTF-8 `.md` file with YAML 1.2 frontmatter delimited by `---` and a Markdown body. Canonical serialization uses LF line endings, deterministic key ordering, stable list ordering where order is semantic, and a final newline.

Example:

```markdown
---
id: article:01JEXAMPLE
type: article
schema_version: 1
body_grammar_version: 1
status: draft
locale: fa-IR
title: عنوان مقاله
slug: example-story
published_at: null
author_ids: []
category_ids: []
tag_ids: []
provenance:
  origin: editorial
---

# عنوان مقاله

متن مقاله در اینجا قرار می‌گیرد.
```

The example is illustrative. Entity-specific schemas define required fields and allowed values. Do not copy it as a valid record until the corresponding schema and parser fixture pass.

## YAML rules

- YAML 1.2 safe subset only.
- Reject duplicate mapping keys, aliases, anchors, explicit tags, merge keys, non-finite numbers, and non-string mapping keys.
- Treat timestamps and booleans according to YAML 1.2, not YAML 1.1 implicit coercions.
- No custom constructors or arbitrary object deserialization.
- Round-trip parse/serialize/parse must preserve semantic values and produce deterministic bytes.

## Markdown body

The body contains prose and versioned typed directives/blocks. It must not require Gatsby, JSX, React, executable templates, or arbitrary embedded scripts. Legacy HTML is untrusted migration input and must be converted to semantic Markdown/typed blocks where possible. If safe conversion is not possible, retain the original in migration evidence and create an explicit exception; do not silently make raw legacy HTML the preferred canonical format.

## IDs, paths, and references

- IDs are immutable, opaque, type-prefixed values.
- Filenames are derived from stable IDs or a deterministic ID-to-path map, never mutable titles.
- Internal references use canonical IDs, not source URLs, slugs, labels, or Gatsby keys.
- External references are explicitly typed URLs.
- Every reference must resolve to one record of the expected type.
- File moves do not change record identity.

## Provenance

Imported records carry source repository, immutable source revision/snapshot, source locator, extraction run, extractor version, mapping version, and reconciliation status. Editorially created records carry their creation origin and authoring event without inventing legacy provenance.

## Site settings

Global site identity, social-profile, and feed-output values are typed `site_setting` records under `database/records/site-settings/`. The canonical allowlist is limited to 11 source-backed values used by SEO and RSS generation. These settings supply source-backed configuration only; their presence does not imply that a feed has eligible published content or that a route is indexable (Issue #149). Renderer-specific service-worker, interaction, and style-extraction contracts remain migration evidence or dedicated typed contracts; they are not active Gatsby runtime settings.

## Generated projections

Indexes, JSON/JSONL exports, SQLite, search indexes, route maps, and build payloads are generated from a pinned database revision. They include the source database SHA and generator/schema versions. They are disposable and must be reproducible byte-for-byte.

## Compatibility

A consumer declares supported record schema and body grammar versions. Breaking schema changes require a version bump, migration, fixtures, and compatibility documentation. A renderer may reject unsupported contracts but must not silently reinterpret them.
