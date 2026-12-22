# Guarded canonical record writes

This document defines the local CLI contract for creating and updating canonical
Markdown records. The CLI writes only to the checked-out worktree. It does not
commit, push, open a pull request, or merge changes.

## Write safety

Every canonical write must provide an exact **expected-base-sha**:

- It must be a full 40-character lowercase Git commit SHA.
- It must equal the current **HEAD**.
- The current branch must not be **main** or **master**.
- The entire worktree must be clean before the write begins.
- The records and relationships roots must be the repository's canonical roots.

A stale SHA, protected branch, dirty worktree, non-canonical path, or invalid
record is rejected before the target file is changed. The update command can
also require **expected-record-sha256** to protect the individual record file.

The CLI never accepts a caller-supplied destination path. It derives the
canonical path from the record type and stable ID. It validates the record
against the versioned schema registry, checks stable identity and unique keys,
validates typed references and Markdown body links, and requires provenance
through the record envelope. Provenance and identity fields cannot be changed
by an update.

## Generic create

The JSON input must contain a complete record and may contain a Markdown body:

~~~json
{
  "record": {
    "id": "tag:research-methods",
    "type": "tag",
    "schema_version": 1,
    "name": "Research methods",
    "slug": "research-methods",
    "provenance": {
      "origin": "editorial",
      "recorded_at": "2026-12-22T00:00:00Z"
    }
  },
  "body": ""
}
~~~

Run it from a clean issue-linked feature branch:

~~~sh
BASE_SHA="$(git rev-parse HEAD)"
python3 scripts/phdnews_content.py create \
  --type tag \
  --expected-base-sha "$BASE_SHA" \
  --input /tmp/new-tag.json
~~~

The stable ID must use the type prefix. **page_definition** is the documented
exception and uses the **page:** prefix.

## Generic update

Updates use a patch object. Omitted fields and an omitted body are preserved.
The CLI rejects changes to identity, schema version, provenance, and
type-specific path/identity fields.

~~~json
{
  "patch": {
    "name": "Research methods and practice"
  }
}
~~~

~~~sh
BASE_SHA="$(git rev-parse HEAD)"
RECORD_SHA="$(sha256sum database/records/taxonomy/tags/research-methods.md | cut -d' ' -f1)"
python3 scripts/phdnews_content.py update \
  --id tag:research-methods \
  --expected-base-sha "$BASE_SHA" \
  --expected-record-sha256 "$RECORD_SHA" \
  --input /tmp/tag-patch.json
~~~

An update must resolve to the record's existing canonical path. Moving a record
is a separate migration and is never inferred from an update payload.

## Supported canonical record families

| Type | Canonical directory |
|---|---|
| article | database/records/articles/ |
| author | database/records/authors/ |
| media_asset | database/records/media/ |
| discussion_entry | database/records/discussions/ |
| category | database/records/taxonomy/categories/ |
| tag | database/records/taxonomy/tags/ |
| topic | database/records/taxonomy/topics/ |
| page_definition | database/records/presentation/page-definitions/ |
| menu | database/records/navigation/menus/ |
| icon | database/records/design/icons/ |
| icon_map | database/records/design/icon-maps/ |
| migration_exception | database/records/exceptions/ |
| design_token | database/records/design/tokens/ |
| theme | database/records/design/themes/ |
| responsive_contract | database/records/design/responsive-contracts/ |
| site_setting | database/records/site-settings/ |
| creative | database/records/advertising/creatives/ |
| placement | database/records/advertising/placements/ |
| relationship | database/relationships/{family}/ |

Relationship families are derived from a closed mapping of supported typed
edges: **navigates_to** and **maps_icon** use **navigation**;
**uses_design_token** and **uses_breakpoint** use **design**;
**uses_creative** uses **advertising**; and **uses_font_face** uses
**presentation**. Unknown relationship types and mismatched endpoint types
are rejected. **navigates_to** targets are limited to articles, categories,
tags, topics, and page definitions.

## Legacy commands

The existing **create-article**, **create-tag**, **reply**, and **update-article**
commands remain available, but now also require **--expected-base-sha**.
**update-article** additionally requires **--expected-sha256**. These commands
use the same guarded validation path; article slugs remain immutable.

## Pull-request boundary

The CLI leaves a validated working-tree change on the feature branch. The
change must still be reviewed by repository CI and delivered through a PR.
It never writes to **main** or invokes GitHub APIs. The issue-linked PR creation,
idempotency, and retry workflow remains a separate acceptance item under
Issue #266; this document does not claim that workflow is already available.
