# PhDNews legacy extraction model

**Status:** Normative extraction protocol for migration runs.  
**Protocol version:** 1.0  
**Canonical target:** Git/Markdown database defined by the PhDNews architecture and storage contract.

## 1. Objective and completeness claim

The extraction system must make every migrated fact traceable to a source, every source item traceable to an extraction disposition, and every transformation reproducible. It covers both the content database and the publishing product needed to reconstruct the site.

Completeness is measured against the declared and discovered source universe. It does not prove that inaccessible systems, deleted records, undocumented external services, or unobserved runtime states do not exist. Such gaps must be explicit.

## 2. Pipeline and trust boundaries

~~~text
Pinned legacy sources
  ├─ relational database / exports
  ├─ Gatsby + React source
  ├─ GraphQL schema and operations
  ├─ public build (HTML, page-data, routes)
  ├─ assets and styles
  ├─ configuration / integrations
  └─ controlled runtime observations
          |
          v
  Discovery + source inventory
          |
          v
  Immutable evidence snapshots + checksums
          |
          v
  Source-specific deterministic extractors
          |
          v
  Raw staging (non-canonical, access-controlled)
          |
          v
  Versioned Intermediate Representation (IR)
          |
          +---- field / identity / relationship mappings
          |
          v
  Reconciliation + exception register
          |
          v
  Canonical Markdown generation
          |
          v
  Schema, reference, route and rendering validation
          |
          v
  Acceptance report + pinned evidence
~~~

Raw evidence, IR, and canonical Markdown are separate trust zones. Source snapshots are immutable evidence; IR is a normalized working representation; Markdown is the reviewed target system of record. Derived JSON, JSONL, SQLite, search indexes, and route maps are disposable projections.

## 3. Source coverage matrix

| Source surface | Enumerate | Extract | What it proves | Common blind spot |
|---|---|---|---|---|
| Relational database | Tables, views, columns, keys, constraints, indexes, row/status distributions | All in-scope rows, taxonomies, metadata, relation keys | Stored values at snapshot time | Code-defined presentation and runtime |
| Gatsby/React source | All tracked files, imports, components, templates, routes, constants, conditions | Props/defaults, hardcoded values, component composition, event handlers, source maps where available | Authored implementation contracts | Environment-dependent output and live remote data |
| GraphQL | Types, fields, queries, fragments, generated operations | Query shapes, field selections, relation traversal, remote schema contracts | Build/runtime data access contract | Data values and query results |
| Public build | Routes, HTML, page-data, sitemap, RSS, static output | Every published page artifact and route mapping | One specific published build | Drafts, hidden records, alternate runtime states |
| Assets and styles | Files, fonts, icon sets, CSS/SCSS, source maps, image variants | Checksums, dimensions, references, tokens, breakpoints, selectors | Visual resources and authored styling | Actual runtime selection/visibility |
| Configuration/integrations | Gatsby config, package/plugin versions, environment variable names, external endpoints | Non-secret settings, plugin options, integration contracts | Build and delivery configuration | Secret values and external system state |
| Runtime observation | Routes, viewports, states, interactions, network-visible behavior where authorized | Reproducible observation cases and outputs | Observed behavior under stated conditions | Unobserved states and historical behavior |

Sources are complementary, not interchangeable. Do not treat a public build as the source of truth for fields omitted from the build. Do not treat a database export as a complete representation of menus, footer links, advertising logic, templates, or UI behavior.

## 4. Source pinning and evidence custody

Each source descriptor records source ID/type/name/owner/locator, access classification, exact repository ref and full commit SHA, database snapshot/export ID and schema version, build ID and build commit, acquisition method, timestamp, tool/adapter version, encoding, digest, pagination/export completion evidence, and raw artifact location/retention policy.

Never rewrite or replace an acquired snapshot. A new source state gets a new immutable snapshot and extraction run. Use SHA-256 for file/artifact integrity; preserve provider-native object IDs and Git object SHAs separately.

For database exports, use a consistent snapshot/transaction when supported. Record whether concurrent writes could have affected the export. Export all relevant schemas, including custom and plugin-owned tables; record excluded system tables with reasons. Preserve source-native types and explicit null semantics.

Availability is one of available, partial, inaccessible, or not_applicable. An inaccessible source is not an empty source. Never embed credentials or secret values in manifests.

## 5. Item-level inventory model

Inventory is item-level, not just a list of source categories. Each item includes:

| Field | Meaning |
|---|---|
| inventory_id | Stable ID within the inventory/run |
| source_id | Pinned source descriptor |
| item_type | table, column, row-partition, file, component, template, query, route, asset, behavior, setting, etc. |
| locator | Exact table/column/key, repository path, route, asset path, or observation ID |
| fingerprint | Content hash, source-native ID, row count, or other stable evidence |
| classification | Content, taxonomy, presentation, design, delivery, integration, behavior, infrastructure |
| dependencies | Other inventory IDs or source-native references |
| target_candidate | Proposed target entity/contract; may be unknown |
| disposition | pending, extracted, mapped, retained_raw, excluded_approved, unavailable, ambiguous |
| evidence_refs | Snapshot/artifact references proving the inventory item |
| notes | Non-authoritative interpretation and caveats |

For every discovered source family, include a complete enumeration proof: API pagination completion, recursive tree count, database row counts, file manifest, or equivalent. A sampled inspection helps understanding but never counts as complete inventory.

A family with 14 ad implementations is 14 inventory items. If later analysis proves multiple implementations share a renderer, record explicit equivalence relationships while retaining all original identities and per-instance differences.

## 6. Source-specific extraction adapters

Adapters are source-specific and versioned:

| Adapter | Minimum output |
|---|---|
| Database | Schema manifest, table/column metadata, ordered row partitions, primary/foreign keys, null/status distributions |
| Source tree | Complete file manifest, component/template/route/constant/import references, code symbol inventory |
| GraphQL | Schema/type/field manifest, query/fragment inventory, field selections and relation traversal |
| Build | Route manifest, HTML/page-data records, metadata, canonical links, sitemap/RSS entries |
| Asset | File manifest, SHA-256, media type, dimensions/duration, variants, inbound usage references |
| Style | Design tokens, typography, spacing, breakpoints, selectors, component/style links, theme variants |
| Navigation | Menu hierarchy, ordering, target, icon/class, visibility, active state, responsive behavior |
| Advertising | Implementation, placement, creative, targeting, schedule, frequency, visibility and fallback rules |
| Runtime | Observation cases, preconditions, viewport/state, action, result, side effects, evidence |

Static analysis should enumerate source definitions and references without executing untrusted code. Runtime observations are a separate adapter and must record exact conditions; an observation is not a universal behavior claim.

## 7. Intermediate Representation (IR)

IR is independent of target Markdown syntax. It supports multiple source facts for one target field and preserves uncertainty.

~~~yaml
ir_version: "1"
entity:
  type: article
  migration_id: "article:legacy:123"
  target_id: null
  source_keys:
    - source_id: legacy-db
      namespace: wordpress
      table: wp_posts
      primary_key: "123"
  fields:
    title:
      state: value
      raw_value: "Original title"
      normalized_value: "Original title"
      provenance:
        - source_id: legacy-db
          locator: "wp_posts.ID=123.post_title"
          snapshot_digest: "sha256:..."
          extractor: "database/1.0"
          rule: "article-title/1"
  relationships: []
  disposition: pending
~~~

Field state is explicit: value, null, empty, absent, unknown, or conflict. Do not collapse these into one nullable value. A field may have multiple provenance entries. Keep raw_value even when normalized_value is produced. Large/binary values are referenced by content digest and controlled storage locator, not embedded into YAML.

A derived value identifies its formula, input field references, rule version, and derivation timestamp. An inference is marked as inference and must never overwrite a source fact.

## 8. Field mapping and precedence

Every source field receives exactly one current disposition:

- direct: semantics and representation match.
- transformed: deterministic conversion with a named rule.
- split: one source field maps to multiple target fields.
- merged: multiple source fields map to one target field with a deterministic merge rule.
- derived: target value computed from explicit source inputs.
- retained_raw: preserved in a namespaced legacy payload until semantics are known.
- excluded_approved: intentionally omitted with evidence and named approval.
- unavailable: source did not expose the value.
- ambiguous: source evidence conflicts or meaning is unclear; quarantine pending review.

Each mapping entry identifies source field(s), target field(s), rule ID/version, null/empty handling, lossiness, test fixture, precedence, reviewer, and status.

When sources disagree, do not use a universal source ranking. Define precedence per field family. For example, database rows may own stored article body, source code may own hardcoded menu labels, and build output may confirm the published canonical URL. Retain all competing evidence even after selecting an authoritative value.

## 9. Relationship ledger

Represent relations separately from scalar fields. Each edge records stable edge ID and relationship type; source and target source keys; target entity IDs after resolution; position/order, role, cardinality, locale/context; provenance and transformation rule; and resolution state (resolved, missing_target, ambiguous_target, excluded_approved).

Never resolve references by title, slug, display name, or URL alone. Use source-native foreign keys and explicit crosswalks. Validate one-to-one, one-to-many, many-to-many, parent-child, ordering, and cyclicity according to the relationship contract.

## 10. Run manifest, checkpoints, and reproducibility

Each run has a unique ID and captures source pins, scope, tool versions, mapping/schema versions, timestamps, output digests, counts, checkpoint state, and exception summary.

Checkpoint keys include source ID, partition/locator range, input digest, extractor version, and output digest. Resume only if the input digest and extractor version still match. If either changes, invalidate the affected checkpoint and re-extract that partition.

For identical pinned sources, mapping rules, schemas, and tool versions, canonical entity files, relationship files, and reconciliation totals must be byte-stable. Isolate volatile run metadata from canonical record content. Preserve deterministic sort order and stable ID allocation. Repeated execution must not duplicate records or mutate IDs.

## 11. Exception register

Every loss, conflict, unavailable value, inaccessible source, failed reference, unsupported asset, unobserved behavior, or approved exclusion is an exception with ID, source locator, target candidate, severity/category, exact evidence, impact, state, owner, proposed disposition, approval, and resolution evidence.

Severity is critical, high, medium, or low. Missing article bodies, primary identifiers, required relationships, route mappings, critical page templates, ad visibility behavior, or referenced media are critical until evidence proves otherwise.

## 12. Reconciliation and acceptance metrics

| Metric | Acceptance target |
|---|---:|
| Declared source surfaces with pinned or explicit unavailable state | 100% |
| Discovered inventory items with a disposition | 100% |
| Source fields with explicit mapping disposition | 100% |
| In-scope records with extraction disposition | 100% |
| Required relationship references resolved | 100% |
| Unexplained record loss | 0 |
| Unexplained relationship loss | 0 |
| Unmapped critical routes/components/placements | 0 |
| Unresolved critical exceptions | 0 |
| Deterministic rerun differences | 0 |

Counts are partitioned by entity type, status, locale, and source. Compare values, not just counts. Compare media digests and usage; compare route maps and rendered output; test empty/null/false/zero values and ordering. Any tolerated differences must be named, quantified, justified, and approved.

## 13. Security, privacy, and rights

- Do not store credentials, tokens, database connection strings, secret environment values, or raw user personal data in Git, issues, CI artifacts, or logs.
- Keep sensitive source snapshots in an approved restricted store. Commit only redacted manifests and cryptographic digests.
- Respect source-system access controls, retention, privacy, copyright, and media licensing.
- Record asset rights and source URL/owner where known. Unclear rights become exceptions, not assumed permission.
- Do not execute legacy application code or third-party plugins during static extraction. Runtime observation requires an isolated, authorized environment.
- Redact examples and fixtures; use synthetic or explicitly approved samples.

## 14. Operational work layout

~~~text
migration/
├── inventory/
│   ├── sources/
│   ├── database/
│   ├── source-code/
│   ├── graphql/
│   ├── build/
│   ├── assets/
│   └── runtime/
├── snapshots/                 # protected storage references; raw private data not committed
├── extractors/
├── mappings/
│   ├── fields/
│   ├── entities/
│   ├── relationships/
│   ├── components/
│   └── assets/
├── intermediate/
├── manifests/
├── checkpoints/
├── exceptions/
├── reconciliation/
└── reports/
~~~

Tooling should be separated by deterministic responsibility:

~~~text
tools/migration/
├── discover_sources
├── inventory_database
├── extract_database
├── inventory_source_tree
├── extract_gatsby
├── extract_graphql
├── extract_build
├── extract_assets
├── extract_styles
├── extract_runtime
├── normalize_ir
├── validate_mappings
├── generate_markdown
├── reconcile
└── validate_acceptance
~~~

These names define adapter boundaries, not a claim that executables already exist. Implement the smallest deterministic adapter per discovered source type, with fixtures, structured logs, resumable checkpoints, and failure tests. Do not create a monolithic migration script.

## 15. Phased execution and gate ownership

| Phase | Deliverable | Gate |
|---|---|---|
| 0. Access and scope | Source descriptors, scope, privacy/rights boundaries | D |
| 1. Discovery/inventory | Complete itemized inventory and enumeration proof | I |
| 2. Snapshot/extraction | Immutable evidence and raw extraction manifests | X |
| 3. Normalize/map | Versioned IR, field and relationship ledgers | N |
| 4. Generate | Canonical Markdown and generated indexes | G |
| 5. Reconcile | Field/record/reference/route/render diffs and exception dispositions | R |
| 6. Accept | Acceptance report and reproducibility evidence | A |

A gate may be blocked with evidence. It may not be marked passed based on a plan or partial sample.

## 16. PhDNews-specific investigation leads

The following are leads from prior source inspection, not a completed current inventory: Gatsby/React navigation and footer components, widget components, post/shared/status/category templates, SCSS/style modules, FontAwesome/icon assets, GraphQL-backed content, and multiple ad implementations (previously observed at least 14). Re-enumerate against the pinned legacy commit; do not reuse these counts as current coverage.

The known legacy source location is https://gitlab.com/p1458/phdnews, with the public build under gatsby-site/public. Pin the exact GitLab ref/commit before extraction. Repository-wide counts and public-build counts are different populations and must never be combined.

## 17. Related contracts

- [PhDNews architecture index](../README.md)
- [Domain model](../architecture/domain-model.md)
- [Presentation model](../architecture/presentation-model.md)
- [Storage contract](../architecture/storage-contract.md)
- [Migration and evidence overview](../architecture/migration-and-evidence.md)
- [PhDNews Legacy Extraction Skill](../../../.agents/skills/phdnews-legacy-extraction/SKILL.md)


## 17. Markdown conversion and canonical reconciliation

The deterministic HTML-to-Markdown and canonical-promotion rules are specified in [Markdown conversion contract](markdown-conversion-contract.md). Converter behavior changes require a version increment, fixtures for the affected HTML structures, deterministic staging checks, and exact canonical-promotion validation. Canonical editorial content must never be overwritten by a generated body unless the difference is proven to be an explicitly allowed, non-semantic normalization.
