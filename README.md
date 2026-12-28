# PhDNews Markdown Database

A renderer-independent, Git-native Markdown database for PhDNews.

**The database is the product. A website framework or build system is only a consumer.** Gatsby is not a required runtime. Future consumers may include Fastfeed/Astra or other renderers without changing the canonical data model.

## Current status

The canonical database is populated under [database/records](database/records/) and [database/relationships](database/relationships/): 1,043 typed records (717 record-family records and 326 typed relationships), 80 media assets, and 268 taxonomy terms. The latest committed [acceptance report](migration/reports/database-acceptance.json) records **1,098 passing repository tests**, zero canonical schema errors, zero dangling references, and zero body-link errors, with overall status **passed with documented exceptions**. The [taxonomy draft validation](migration/reports/taxonomy-markdown-draft-validation.json) validates 268/268 drafts; [taxonomy membership reconciliation](migration/reports/taxonomy-membership-reconciliation.json) resolves 691/691 edges with zero ambiguous, duplicate, unavailable, unresolved, or wrong-type edges. The acceptance report records 6 accepted, 1 open, and 8 resolved exceptions. Media assets use schema v2: canonical records contain no local filesystem locators; local build inputs and exact historical source paths remain in the noncanonical migration manifest. The top-level content/ and relationships/ trees remain preserved migration/extraction evidence; they are not the canonical source of truth. W3 database operations (schema-driven writes, optimistic concurrency, and issue-linked PR transport) and W4 pinned consumer/release contracts are complete.

The author-identity limitation remains a documented source boundary, not an open backlog item: [Issue #427](https://github.com/mojtaba-arvin/phdnews-md/issues/427) was closed as not planned/out of scope on 2026-12-26. The pinned source projection exposes author names but no verified stable numeric identity; the latest acceptance report records 204 unresolved GraphQL author projections and zero verified WordPress database IDs. Name-based joins and guessed IDs remain prohibited. The report also preserves the unconfirmed AD13 active-placement boundary and three missing exact media source variants; three same-identity media fallbacks are verified. The only deferred performance-evidence follow-up is [Issue #392](https://github.com/mojtaba-arvin/phdnews-md/issues/392), still at 0/20 qualifying warm incremental Pages samples; only genuine cache-hit incremental deployments count, not cold, synthetic, or no-op runs.

The preview-recovery fix tracked by [Issue #455](https://github.com/mojtaba-arvin/phdnews-md/issues/455) was merged through [PR #460](https://github.com/mojtaba-arvin/phdnews-md/pull/460). The fix tolerates absent or empty optional metrics output while preserving fail-closed handling for malformed non-empty evidence and stale-base PR reconstruction.

See the [project positioning](docs/project-positioning.md), [execution specification](docs/EXECUTION-SPECIFICATION.md), [database work plan](docs/phdnews/database-work-plan.md), [database boundary](database/README.md), [entity model](database/ENTITY-MODEL.md), and [storage contract](database/STORAGE-CONTRACT.md).

## Principles

- Git and structured Markdown are the canonical source of truth.
- YAML 1.2 frontmatter carries stable identity, typed metadata, references, and provenance.
- Markdown bodies contain editorial prose and renderer-neutral declarative blocks.
- Stable IDs, not titles, slugs, URLs, or legacy keys, identify records.
- Relationships are explicit and validated.
- Migration evidence is preserved separately from curated canonical records.
- Generated indexes and exports are deterministic projections of a pinned commit.
- Renderers consume an exact database SHA; they do not define or mutate the canonical model.

## Repository areas

| Path | Responsibility |
|---|---|
| `database/` | Canonical source of truth for supported record families, typed relationships, and contracts |
| `content/`, `relationships/` | Existing migration/extraction outputs pending reconciliation |
| `migration/` | Extraction evidence, mappings, reconciliation, exceptions, and reports |
| `schemas/` | Versioned record and relationship schemas |
| `scripts/`, `tools/` | Importers, parsers, validators, and projections |
| `generated/` | Reproducible derived indexes and exports |
| `tests/` | Unit, integration, and conformance tests |

## GitHub automation and agent guidance

The public Agent Skill catalog is maintained at [`.agents/skills/README.md`](.agents/skills/README.md). Read [Gateway operation routing](docs/gateway-operation-routing.md) before privileged repository administration; routine GitHub collaboration should use the connected GitHub integration when it supports the exact action.

Use this template to create a repository with the managed baseline. The initializer binds trusted identity to the numeric GitHub user ID; no Organization is required for a personal repository. Template enabled is a prerequisite before adopters can use it. Organization Projects v2 (GH-018) is an optional organization capability, not a prerequisite for personal repositories.

The standard Gateway path supports both Personal and Organization-owned destinations. Keep any emergency/developer fallback explicitly separate from the standard Gateway path and subject to the target repository's permissions and governance.

The protected database-channels branch contains release-channel pointers and is an operational branch, not disposable development work. It must not be deleted as part of feature-branch cleanup.

### Propose a shared baseline update

Use the connected Gateway contract for shared baseline changes. Preview is read-only and returns the deterministic plan digest and destination base SHA. Apply must reuse those exact values and the deterministic idempotency key returned by Preview; it must also inspect an existing PR before creating another one. Applying requires destination Contents:write, Workflows:write, Issues:write, and Pull requests:write.

Bootstrap adoption uses the registered operation:

```json
{
  "operation": "bootstrap.adoption",
  "destination_repository": "OWNER/REPOSITORY"
}
```

For an existing adopter, request Preview:

```json
{
  "operation": "template_update_preview",
  "destination_repository": "OWNER/REPOSITORY",
  "destination_base_sha": "FULL_BASE_SHA"
}
```

Apply only the plan returned by Preview:

```json
{
  "operation": "template_update_apply",
  "destination_repository": "OWNER/REPOSITORY",
  "destination_base_sha": "FULL_BASE_SHA",
  "plan_digest": "EXACT_PLAN_DIGEST_FROM_PREVIEW",
  "idempotency_key": "EXACT_IDEMPOTENCY_KEY_FROM_PREVIEW",
  "existing_pr": "INSPECT_BEFORE_CREATE"
}
```

## Development and validation

Python 3 is required. Install test dependencies from `requirements-test.txt`.

```bash
make test
```

Canonical record search reads only `database/records/` and `database/relationships/`. It searches frontmatter and Markdown bodies case-insensitively, supports a record-type filter, and returns stable ID-ordered pages:

```bash
python3 scripts/phdnews_content.py search "research methods" --type article --page 1 --page-size 50
```

Search pagination is bounded to 1–100 records per page. The command does not search the extraction trees under `content/` or `relationships/`.

Canonical snapshot export requires the exact checked-out Git commit SHA. It validates the clean database, includes both records and typed relationships, and emits deterministic JSON with schema/body-grammar versions:

```bash
python3 scripts/phdnews_content.py export --source-sha "$(git rev-parse HEAD)" --output generated/exports/phdnews-database.json
```

The exporter rejects a SHA that differs from the checked-out commit and never reads the extraction trees under `content/` or `relationships/`.

Schema-driven content writes are available through the generic `create`/`update` commands and the issue-linked `content-write-v1` workflow. Requests pin the expected base SHA (and optionally the record digest), validate references, create an isolated branch and PR, and auto-merge only after required checks. See [Content write operations](docs/phdnews/content-write-operations.md) and [Content request auto-merge lifecycle](docs/phdnews/content-request-auto-merge-lifecycle.md).


Existing migration-output checks remain available:

```bash
make database-check
make content-validate
```

Useful validation commands:

- `make content-validate` validates canonical database records and relationships.
- `make database-check` runs canonical database validation and migration checks.
- `make extraction-content-validate` validates the preserved extraction trees separately.
- `make test` runs the complete repository test suite.

The consolidated evidence is recorded in [`migration/reports/database-acceptance.json`](migration/reports/database-acceptance.json); it distinguishes schema/reference validity from the remaining documented migration and consumer gates.
