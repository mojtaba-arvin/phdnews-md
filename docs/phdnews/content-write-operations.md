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

Updates use a patch object. Omitted top-level fields and an omitted body
are preserved. Patch application is a top-level replacement: nested objects
are replaced as a whole, not recursively deep-merged. Supply the complete
nested object when changing one of its members. A supplied body replaces the
complete Markdown body.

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

## Issue-linked pull-request workflow

The repository-local workflow in `.github/workflows/content-write-v1.yml`
accepts a strict request comment on an **open issue**. Only a comment authored
by the repository owner is processed; pull-request comments and comments from
other actors are ignored. The first line must be exactly
`content-write:v1`. The JSON body is validated by
`schemas/phdnews/content-write-request-v1.schema.json`.

A request cannot select a repository, branch, ref, or destination path. The
workflow derives the issue-scoped branch and canonical path, and requires
`expected_base_sha` to equal the live `main` SHA before it starts and again
before it pushes or opens a PR.

### Create request

~~~text
content-write:v1
{
  "request_id": "create-tag-research-methods-01",
  "operation": "create",
  "expected_base_sha": "<current-40-character-lowercase-main-sha>",
  "type": "tag",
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
  }
}
~~~

### Update request

~~~text
content-write:v1
{
  "request_id": "update-tag-research-methods-01",
  "operation": "update",
  "expected_base_sha": "<current-40-character-lowercase-main-sha>",
  "type": "tag",
  "id": "tag:research-methods",
  "expected_record_sha256": "<optional-64-character-record-file-sha256>",
  "patch": {
    "name": "Research methods and practice"
  }
}
~~~

The request schema rejects unknown top-level properties, including caller-
supplied paths, branch names, repository names, and refs. Create requests carry
a complete record. Update requests carry a stable ID and a patch. The optional
`expected_record_sha256` adds per-record optimistic concurrency on top of the
required main-commit check. For updates, `type` must match the existing
canonical record type; the workflow loads the canonical dataset and rejects
missing records, invalid datasets, or type mismatches before creating a branch.
A `body` string may be supplied for Markdown-backed records; when omitted on
update, the current body is preserved.

### Execution and checks

1. The workflow verifies the owner actor, open issue, request schema, and
   deterministic payload hash.
2. It creates `feat/issue-<number>-content-write-<request_id>` from the exact
   expected main SHA and invokes the guarded CLI with a temporary input file
   outside the repository.
3. It validates the canonical database, runs the complete test suite, checks
   the branch and commit-message policies, and confirms that the request commit
   changes only the derived canonical record path.
4. It pushes the feature branch and opens a PR with `Refs #<issue-number>`.
   It never writes to `main`, closes the issue, or enables auto-merge.
5. Because the PR is created with the workflow's scoped `GITHUB_TOKEN`, the
   workflow explicitly dispatches `canonical-database.yml`, `policy.yml`, and
   `database-preview-validation.yml` on the request branch. The preview dispatch
   receives the exact expected base SHA. If canonical report generation advances
   the branch, canonical validation is dispatched again on the final head; policy
   and preview checks then run against that same final head. The canonical PR
   workflow dispatches these checks only when it actually pushes a generated
   `GITHUB_TOKEN` commit; unchanged generated output does not create duplicate runs.
   The follow-up `pull_request` event therefore never depends on manual approval.
6. A machine-readable `content-write-result:v1` issue comment is posted only
   after the result is known.

The writer uses only repository-local GitHub Actions and the built-in
`GITHUB_TOKEN`; it does not depend on the Gateway, a PAT, or an external
service. Write permissions are scoped to this owner-gated job.

### Idempotency, retries, and terminal results

The payload hash is computed from canonical JSON. The request ID is bound to
that hash and to the expected base SHA.

- Repeating the same request ID and payload returns the existing result.
- Reusing a request ID with a different payload is a `CONFLICT`.
- If a branch push succeeded but PR creation failed, a retry verifies the
  request metadata and resumes PR creation instead of writing a second record.
- If the PR exists but the result comment was not posted, a retry discovers the
  matching PR and resumes the checks/result path.
- A `STALE_BASE` result is terminal for that request ID. Refresh the main SHA
  and submit a new request ID; the workflow does not silently rebase a write.

Result statuses are `PR_OPENED`, `ALREADY_MERGED`, `STALE_BASE`,
`REJECTED`, `CONFLICT`, `VALIDATION_FAILED`, and `ERROR`. Validation and
runner failures are recorded with diagnostics; retrying the same request ID
and unchanged payload resumes from any verified branch or PR state.

See [safe content deletion and relationship lifecycle](content-delete-operations.md) for the versioned logical/physical delete contract and separate physical-delete authorization.

## Pull-request boundary

The local CLI leaves a validated working-tree change on a feature branch and
never commits, pushes, opens a PR, or writes to **main**. The repository-local
issue-comment workflow owns the separate GitHub API boundary: it creates the
feature branch and PR, dispatches required checks, and records the result.
