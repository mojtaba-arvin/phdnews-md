# PhDNews Markdown Database

A renderer-independent, Git-native Markdown database for PhDNews.

**The database is the product. A website framework or build system is only a consumer.** Gatsby is not a required runtime. Fastfeed, Astra, or another renderer may consume an exact database snapshot without changing the canonical data model.

## Current status

The canonical database lives in [database/records](database/records/) and [database/relationships](database/relationships/): 1,043 typed records (717 record-family records and 326 typed relationships), including 80 media assets and 268 taxonomy terms. The latest committed [acceptance report](migration/reports/database-acceptance.json) is authoritative for the exact test count and validation evidence. At the current baseline it records zero schema errors, zero dangling references, and zero body-link errors, with overall status **passed with documented exceptions**.

The accepted author-identity exception tracked by [Issue #427](https://github.com/mojtaba-arvin/phdnews-md/issues/427) remains unresolved at the source boundary: the pinned source projection exposes an author name but not a verified stable numeric identity. Name-based joins and guessed IDs are prohibited. The non-blocking Pages performance gate [Issue #392](https://github.com/mojtaba-arvin/phdnews-md/issues/392) remains at 0/20 qualifying warm incremental samples; only genuine cache-hit incremental deployments count, and synthetic/no-op runs must not be manufactured.

W3 database operations and W4 read-only consumer/release contracts are implemented. The preview-recovery fix for [Issue #455 / PR #456](https://github.com/mojtaba-arvin/phdnews-md/pull/456) has green automated checks and native auto-merge enabled, but the repository's independent-approval rule remains authoritative; no protection bypass is used.

See the [project positioning](docs/project-positioning.md), [execution specification](docs/EXECUTION-SPECIFICATION.md), [database work plan](docs/phdnews/database-work-plan.md), [database boundary](database/README.md), [entity model](database/ENTITY-MODEL.md), and [storage contract](database/STORAGE-CONTRACT.md).

## Principles

- Git and structured Markdown are the canonical source of truth.
- YAML 1.2 frontmatter carries stable identity, typed metadata, references, lifecycle state, and provenance.
- Markdown bodies contain editorial prose and renderer-neutral declarative blocks.
- Stable IDs, not titles, slugs, URLs, or legacy keys, identify records.
- Relationships are explicit and validated against the expected record type.
- Migration evidence is preserved separately from curated canonical records.
- Generated indexes and exports are deterministic projections of a pinned commit.
- Renderers consume an exact database SHA; they do not define or mutate the canonical model.
- Unknown source values remain explicit; they are not inferred from names or presentation fields.

## Repository areas

| Path | Responsibility |
|---|---|
| database/ | Canonical records, typed relationships, entity model, and storage contract |
| content/, relationships/ | Preserved migration/extraction outputs; not the canonical source |
| migration/ | Source inventories, mappings, reconciliation, exceptions, and acceptance reports |
| schemas/ | Versioned record and relationship schemas |
| scripts/, tools/ | Importers, parsers, validators, authoring commands, and projections |
| generated/ | Reproducible derived indexes and exports |
| tests/ | Unit, integration, and conformance tests |
| docs/phdnews/ | Consumer, write, release, and operational contracts |

## Product and engineering contracts

- [Project positioning](docs/project-positioning.md) explains the product boundary and evidence-backed value proposition.
- [Execution specification](docs/EXECUTION-SPECIFICATION.md) records functional requirements, non-functional gates, risks, and open decisions.
- [Consumer contract v1](docs/phdnews/consumer-contract-v1.md) defines the pinned, read-only consumer boundary.
- [Database release contract v1](docs/phdnews/database-release-contract-v1.md) defines immutable snapshots and release verification.
- [Content write operations](docs/phdnews/content-write-operations.md) and the [content request auto-merge lifecycle](docs/phdnews/content-request-auto-merge-lifecycle.md) define issue-linked writes.
- [Database work plan](docs/phdnews/database-work-plan.md) records implementation milestones and operational evidence.

## GitHub automation and agent guidance

The repository-specific Agent Skill catalog is maintained in [.agents/skills/README.md](.agents/skills/README.md). Read [Gateway operation routing](docs/gateway-operation-routing.md) before privileged repository administration. Gateway is an optional authorized control plane for repository operations; it is not a runtime dependency of the canonical database or read-only consumer contract.

Canonical content changes use the issue-linked content-write-v1 workflow and a reviewable pull request. The workflow pins the expected base SHA, validates schema and references, and creates an isolated branch/PR. A separate lifecycle workflow enables native auto-merge only after the exact validated PR head has all required checks; the source Issue is closed only after the merge SHA is read back and a terminal success result is posted. Direct writes to main are not part of this workflow.

This repository is an existing Bootstrap consumer. For shared-baseline maintenance, use the existing-consumer Template Update route documented in [Gateway operation routing](docs/gateway-operation-routing.md), with an immutable, qualified source and a read-only Preview before Apply. Do not use the initial-adoption route for this schema-v2 consumer. Generated branches must satisfy the destination repository's branch-name validator.

The protected database-channels branch contains release-channel pointers and is an operational branch, not disposable development work. It must not be deleted as part of feature-branch cleanup.

## Development and validation

Python 3 is required. Install test dependencies from requirements-test.txt.

    make test
    make database-check
    make content-validate
    make extraction-content-validate

Canonical record search reads only database/records and database/relationships. It searches frontmatter and Markdown bodies case-insensitively, supports a record-type filter, and returns stable ID-ordered pages:

    python3 scripts/phdnews_content.py search "research methods" --type article --page 1 --page-size 50

Search pagination is bounded to 1–100 records per page. The command does not search the extraction trees under content/ or relationships/.

Canonical snapshot export requires the exact checked-out Git commit SHA. It validates the clean database, includes both records and typed relationships, and emits deterministic JSON with schema/body-grammar versions:

    python3 scripts/phdnews_content.py export --source-sha "$(git rev-parse HEAD)" --output generated/exports/phdnews-database.json

The exporter rejects a SHA that differs from the checked-out commit and never reads the extraction trees under content/ or relationships/.

Useful validation targets:

- **make content-validate** validates canonical database records and relationships.
- **make database-check** runs canonical database validation and migration checks.
- **make extraction-content-validate** validates preserved extraction trees separately.
- **make consumer-test** runs the read-only consumer contract tests.
- **make release-test**, **make release-build**, and **make release-verify** validate the immutable release path.
- **make test** runs the complete repository test suite.

The consolidated evidence is recorded in [migration/reports/database-acceptance.json](migration/reports/database-acceptance.json). It distinguishes schema/reference validity from documented source-reconciliation and consumer-performance gates.
