---
name: phdnews-legacy-extraction
description: Use when discovering, extracting, auditing, or migrating the legacy PhDNews relational database, Gatsby/React source, public build, assets, navigation, advertising, presentation, or runtime behavior into the Git-based Markdown database. Enforces source inventory, provenance, loss accounting, deterministic normalization, reconciliation, and acceptance gates.
---

# PhDNews Legacy Extraction

## Purpose

Run a complete, evidence-led extraction of the legacy PhDNews product into the Git-based Markdown database. This Skill governs discovery and migration execution; it does not authorize inventing missing values, bypassing access controls, or declaring completion from generated files alone.

## Trigger

Load this Skill when the task involves:
- Discovering legacy data sources or defining extraction scope.
- Exporting or transforming the relational database.
- Extracting Gatsby/React components, templates, GraphQL contracts, styles, assets, menus, ads, or runtime behavior.
- Building or updating source inventories, field mappings, relationship ledgers, provenance manifests, exception registers, or reconciliation reports.
- Converting legacy records and presentation configuration into canonical Markdown.
- Auditing migration completeness or reproducing legacy routes/pages.

## Non-trigger

Do not load for ordinary authoring of new Markdown content, generic database imports unrelated to PhDNews, or renderer/parser changes that do not affect extraction. Use Dataset Readiness for a separate dataset fitness assessment.

## Authority and invariants

1. The [normative extraction model](../../../docs/phdnews/migration/extraction-model.md) is the canonical protocol. This Skill is its executable workflow, not a second schema authority.
2. The target [storage contract](../../../docs/phdnews/architecture/storage-contract.md) governs Markdown syntax. The [domain model](../../../docs/phdnews/architecture/domain-model.md) and [presentation model](../../../docs/phdnews/architecture/presentation-model.md) govern target concepts.
3. Source evidence outranks assumptions, previous summaries, inferred conventions, and model-generated interpretations.
4. Database, application source, GraphQL schema/queries, public build, static assets, configuration, and controlled runtime observations are independent evidence surfaces. No single surface is presumed complete.
5. Every discovered source item receives an inventory identity and disposition. Unknown, inaccessible, conflicting, excluded, and not-applicable are distinct states.
6. Deterministic tools perform enumeration, extraction, hashing, mapping execution, and validation. An LLM may classify or explain ambiguous evidence but must never silently fill, drop, or rewrite source values.
7. Never commit secrets, credentials, private user data, raw production database dumps, or restricted assets to Git or CI. Store sensitive snapshots in an access-controlled store and commit only safe manifests, hashes, schemas, and redacted evidence.
8. Never overwrite source snapshots. Pin exact source revisions and export digests. A changed source creates a new extraction run.
9. No Markdown generation before Discovery and Inventory gates pass for the declared scope.

## Inputs

Resolve and record:
- Target repository and target commit SHA.
- Legacy repository URL, exact ref and commit SHA (or explicit unavailable state).
- Database export/snapshot identifier, timestamp, schema version, and digest (or unavailable).
- Build artifact identifier and digest, if available.
- Source access method and permissions; never copy credentials into run records.
- Migration scope, exclusions, locales, content statuses, and retention boundaries.
- Mapping/schema version and extractor version.
- Runtime access constraints and whether controlled observation is permitted.

If an essential source is missing, continue inventorying accessible surfaces but mark the missing surface inaccessible/unavailable. Do not infer its contents from the public build.

## Required outputs

A run requires these artifacts or explicit not-applicable records:
- Extraction run manifest with pinned source revisions, tool versions, timestamps, hashes, and checkpoint state.
- Source inventory covering database objects, code files, GraphQL operations/types, build routes/artifacts, assets, configuration, and observed behaviors.
- Immutable raw extraction outputs in a non-canonical staging area.
- Normalized intermediate records with field-level provenance.
- Field mapping ledger and relationship ledger.
- Component/route/asset usage mappings.
- Exception register with owner, severity, evidence, and resolution.
- Reconciliation reports and acceptance decision.
- Canonical Markdown output only after required gates pass.

Templates are in this Skill's templates directory. Operational checklists are in the [execution playbook](references/execution-playbook.md).

## Workflow

### 1. Discover and pin

1. Read target instructions and the PhDNews architecture documents.
2. Inspect the legacy repository, database/export availability, Gatsby app, GraphQL schema/queries, public build, assets, configuration, and runtime access.
3. Record each source surface, exact revision or snapshot ID, acquisition method, timestamp, digest, access limitation, and custody location.
4. Create a unique run ID. Never reuse a run ID for changed source bytes or mapping versions.
5. Classify source authority per field: stored database value, source-code constant/contract, built output, runtime observation, derived value, or unresolved.

**Gate D — Discovery:** every agreed source surface is pinned or has a documented access exception. Scope, exclusions, and security boundaries are explicit.

### 2. Inventory before extraction

Enumerate, not sample:
- Database: tables, views, columns, types, nullability, defaults, constraints, indexes, primary/foreign keys, row counts, status distributions, relation cardinalities.
- Application source: every tracked file; classify components, templates, routes, widgets, navigation, ads, styles, helpers, integrations, and configuration.
- GraphQL: schema types/fields, queries, fragments, generated types, and remote-data references.
- Build: every route, page-data object, HTML page, sitemap/RSS entry, static output, and media reference.
- Assets: every file with path, byte size, media type, dimensions/duration where applicable, checksum, variants, and usage references.
- Runtime: each observed interaction, condition, viewport/state, expected result, side effect, and observation evidence.

Use stable inventory IDs. Store path-level records rather than collapsing multiple implementations into category counts. A shared implementation may be identified later by explicit equivalence mappings; it does not erase original inventory entries.

**Gate I — Inventory:** all discovered items have classification, source locator, count/hash where meaningful, dependencies, extraction state, and target disposition. No unenumerated remainder or silent pagination gap is permitted.

### 3. Extract immutable evidence

1. Use source-specific adapters; do not force unlike sources through one generic scraper.
2. Preserve raw source values and source identifiers. Keep source-native encodings and timestamps alongside normalized values.
3. Export database records with stable ordering and explicit encoding; preserve NULL, empty string, zero, false, status, and soft-delete distinctions.
4. Parse source code statically for definitions, constants, props, imports, route declarations, conditions, and style references. Do not execute untrusted code merely to enumerate it.
5. Extract GraphQL schema and operations independently from database introspection.
6. Capture build output independently; it proves one published build, not the entire source data model.
7. Hash each artifact and record adapter version, input/output digests, warnings, and counts.
8. Checkpoint by source partition/file family and resume only when input and extractor digests still match.

### 4. Normalize into the intermediate representation (IR)

- Keep IR source-neutral and separate from Markdown syntax.
- Every entity receives a stable migration identity and retains its source identity tuple.
- Every field carries value, source locator, source revision/digest, extraction method, transformation rule/version, and confidence/status.
- Keep raw, normalized, and derived values distinct.
- Preserve unknown, null, empty, zero, false, and absent as distinct states.
- Preserve ordered relationships, hierarchy, cardinality, and source relation keys.
- Do not use slug, title, display name, or URL as a substitute for stable identity.
- Resolve conflicts only through explicit precedence rules in the mapping ledger; retain competing evidence.

**Gate N — Normalization:** all extracted records parse into versioned IR; all source fields have a mapping disposition; identity collisions and conflicting values are resolved by rule or quarantined.

### 5. Map and generate Markdown

1. Review field mapping and relationship ledgers before generation.
2. Allowed field dispositions: direct, transformed, split, merged, derived, retained_raw, excluded_approved, unavailable, ambiguous.
3. Every transformation/derivation has a named, versioned, deterministic rule and test fixture.
4. Unmapped values are retained in a namespaced legacy payload or quarantined; never discarded by default.
5. Generate one canonical record per target entity using the target storage contract and schema version.
6. Generate relationships and indexes from stable IDs; generated indexes are not canonical sources.
7. Copy/reference assets only under reviewed rights and storage rules. Preserve original bytes and variants where allowed.
8. Keep output deterministic and idempotent for identical source snapshots, mapping versions, and tool versions.

**Gate G — Generation:** schema validation, unique identity, required-field checks, reference checks, and deterministic rerun checks pass before output is eligible for reconciliation.

### 6. Reconcile source and target

Compare by source identity, not only aggregate counts:
- Records by entity, status, locale, and source partition.
- Field-level values, null/empty semantics, transformations, and preserved raw values.
- Primary/foreign keys, many-to-many links, ordering, hierarchies, and parent-child structures.
- Routes, aliases, canonical URLs, redirects, page templates, layouts, components, and page-data.
- Navigation trees, menu order, icons, active/visibility conditions, footer/social links.
- Every ad implementation, creative, placement, targeting rule, schedule, and visibility condition.
- Media bytes/checksums, variants, dimensions, and references.
- SEO, metadata, structured data, breadcrumbs, sitemap, RSS, localization, and PWA configuration.
- Comments/replies, author/user references, and moderation/status values.
- Representative rendering and controlled runtime behavior.

Every difference is classified as expected transformation, source drift, unavailable evidence, defect, or approved exclusion. Matching counts do not prove semantic equivalence.

**Gate R — Reconciliation:** no unexplained critical record, field, relationship, route, asset, or behavior loss remains. Critical exceptions require explicit owner disposition before acceptance.

### 7. Accept and publish

Acceptance requires all applicable gates D, I, N, G, and R plus security/rights review. Report exact source and target SHAs, run ID, mapping/schema/tool versions, per-source coverage, reconciliation totals, unresolved exceptions by severity, test commands/results, and untested runtime states.

Use precise states: discovered, inventoried, extracted, normalized, generated, reconciled, accepted. Do not say migration complete when only documentation, inventory, extraction, or Markdown generation has completed.

## Stop conditions

Stop the affected partition when source identity/snapshot digest changes mid-run; pagination/export completeness cannot be proven; an extractor truncates/skips/coerces values; permissions are missing; a destructive source operation is proposed; secrets or sensitive data would enter Git/CI/logs; a critical mapping depends on unsupported assumptions; or schema/identity collisions make output ambiguous.

Record the failure and last verified checkpoint. Resume only after the cause is resolved and the input fingerprint is revalidated.

## Invocation checklist

Before starting, state which source surfaces are accessible and what remains unknown. Then execute phases in order. If implementation is requested, build or improve deterministic extractors and tests; do not stop at documentation. If migration is requested, do not stop after writing an extraction plan.
