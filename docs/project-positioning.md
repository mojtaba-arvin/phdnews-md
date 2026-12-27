# PhDNews project positioning

> Evidence-backed product description. This document describes the repository's actual product boundary; it is not a market-size, adoption, or production-readiness claim.

## One-sentence description

The PhDNews Markdown Database is a renderer-independent, Git-native content database that stores PhDNews editorial and presentation data as typed Markdown records, explicit relationships, and immutable, verifiable snapshots.

## The problem

Content data can become coupled to a particular website framework, build pipeline, or legacy extraction format. That coupling makes it difficult to preserve stable identity, reconcile source changes, validate relationships, and let multiple consumers evolve independently.

PhDNews needs a canonical content boundary that is reviewable in Git, independent of Gatsby or any other renderer, and safe for downstream consumers to read at an exact revision.

## What the product provides

### Canonical content storage

The canonical source of truth is database/records plus database/relationships. Records use stable, type-prefixed IDs, YAML 1.2 frontmatter, Markdown bodies, typed references, lifecycle metadata, and source provenance. The top-level content/ and relationships/ trees are retained as migration/extraction evidence; they are not silently treated as canonical data.

### Reconciliation and validation

Versioned schemas, parsers, validators, and deterministic projections make data quality observable. Every internal reference must resolve to one record of the expected type. Unresolved source identity and rights information remain explicit exceptions rather than being inferred from names, URLs, or presentation fields.

### Controlled content changes

Content create/update requests enter through an issue-linked workflow. The workflow pins the expected base SHA, validates the requested change, and opens an isolated pull request. A separate lifecycle workflow can enable native auto-merge only after required checks pass for the exact final PR head and the merge commit is read back.

### Immutable consumer distribution

Consumers use an exact database snapshot and a versioned read-only contract. Release manifests and checksums bind artifacts to their source commit. Preview and production channel pointers are separate from canonical records; consumers do not write back to the source database.

## Intended users and roles

- **Repository maintainers:** operate schemas, migration evidence, validation, releases, and GitHub governance.
- **Content maintainers/editors:** propose editorial record changes through the issue-linked write path. The exact editorial role model and approval policy remain OPEN.
- **Consumer/build engineers:** pin a database revision, verify its manifest, and build a renderer-specific projection.
- **Readers of PhDNews:** consume the downstream publication; this repository does not itself provide the reader-facing website or user interface.
- **Buyer, commercial owner, and formal product decision-maker:** OPEN. No customer, pricing, or commercial operating model is documented.

## Product boundaries

This repository is a content data product and publishing-data boundary. It is not:

- a CMS user interface or hosted editorial service;
- a website renderer, Gatsby application, or required web runtime;
- a replacement for downstream consumer deployment and operations;
- an author-identity resolution service;
- an analytics, advertising measurement, or user-tracking platform;
- evidence that all imported content or media rights have been cleared for unrestricted redistribution.

Fastfeed, Astra, Gatsby-based tools, or other renderers may be consumers. They do not own the canonical data model.

## Core engineering principles

- **Stable identity:** immutable record IDs are authoritative; titles, slugs, URLs, and display names are not keys.
- **Explicit relationships:** references are typed and validated; dangling or ambiguous links fail acceptance.
- **Provenance:** imported records retain source revision, locator, extraction, mapping, and reconciliation evidence.
- **Renderer neutrality:** editorial content uses Markdown and typed declarative blocks, not executable framework components.
- **Reproducibility:** exports and release artifacts are generated from an exact Git commit and verified by digest.
- **Read-only consumers:** consumer adapters read pinned snapshots and never mutate canonical records.
- **Reviewable writes:** content updates use an issue, expected base SHA, isolated branch, PR, required checks, and read-back.
- **Fail-closed exceptions:** missing stable source IDs, rights evidence, or ambiguous references are not guessed.

## Current evidence

The accepted database snapshot contains 1,043 typed records: 717 record-family records and 326 typed relationships, including 80 media assets and 268 taxonomy terms. The committed acceptance report records zero canonical schema errors, zero dangling references, and zero body-link errors, with status passed_with_documented_exceptions.

Two product-level evidence gates remain visible:

1. Issue #427 records the accepted unresolved author-identity source exception. The pinned source projection exposes author.node.name but not a verified stable numeric user identity. Name-based joins and guessed IDs remain prohibited.
2. Issue #392 tracks 20 genuine warm incremental Pages deployments for the 60-second p95 objective. The current qualifying sample count is 0/20. Cold builds, synthetic commits, and no-op deployments do not count.

The exact test count and latest source/build SHAs are maintained in migration/reports/database-acceptance.json and the database work plan rather than copied as permanent claims here.

## Rights, privacy, and operational limits

The repository contains an MIT license, but that does not establish that every imported article, author contribution, discussion, image, or other third-party asset may be redistributed under the same terms. Public release eligibility is governed by record lifecycle and rights metadata. The legal basis and permitted redistribution scope for every source family remain OPEN pending authoritative evidence.

Author and discussion records may contain information about identifiable people. The repository documents source-identity limitations but does not establish a complete privacy classification, retention schedule, data-subject workflow, or jurisdictional compliance review. These must not be inferred from successful schema validation.

The repository provides GitHub Actions logs, generated acceptance reports, issue results, and immutable release evidence. It does not currently document a hosted service SLA, a dedicated support organization, or production service-level monitoring for every downstream consumer.

## Recommended public description

A renderer-independent Markdown database for PhDNews, with typed records, explicit relationships, reproducible releases, and read-only consumer contracts.

See the [execution specification](EXECUTION-SPECIFICATION.md), [entity model](../database/ENTITY-MODEL.md), [storage contract](../database/STORAGE-CONTRACT.md), [consumer contract](phdnews/consumer-contract-v1.md), and [database work plan](phdnews/database-work-plan.md).
