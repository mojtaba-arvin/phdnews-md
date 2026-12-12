# Extraction execution playbook

This reference turns the extraction protocol into an operational checklist. The protocol is authoritative for semantics; this file is the run procedure.

## Preflight

- [ ] Read target AGENTS.md, PhDNews architecture index, storage contract, domain model, presentation model, and extraction model.
- [ ] Resolve the exact legacy GitLab project/ref/commit and verify access.
- [ ] Resolve database snapshot/export, GraphQL schema, build artifact, assets, configuration, and runtime-observation availability.
- [ ] Record scope, content statuses, locales, exclusions, data classification, rights, and retention.
- [ ] Choose a unique run ID and pin extractor, IR, schema, and mapping versions.
- [ ] Confirm where sensitive raw data will be stored; confirm it will not enter Git or CI.

## Discovery checklist

| Surface | Required evidence |
|---|---|
| Database | Schema dump/introspection, tables/views, columns, constraints, indexes, row counts, PK/FK map, status/null distributions |
| Source tree | Full recursive tree, file count, path hashes, language/type classification, symlink/submodule handling |
| Gatsby/React | Components, templates, routes, imports, props/defaults, constants, conditional rendering, event handlers |
| GraphQL | Schema, operations, fragments, generated types, relation traversal, remote endpoints |
| Build | Route list, page-data, HTML, sitemap, RSS, build commit/time, artifact hash |
| Assets | Complete file manifest, checksums, media metadata, variants, inbound references |
| Styles | CSS/SCSS, variables/tokens, breakpoints, typography, icons/fonts, component linkage |
| Configuration | Gatsby config, package lock, plugins, env var names only, external integrations |
| Runtime | Controlled route/state/viewport/action observations with reproducible evidence |

A directory listing, API search result, or sample query is not proof of full enumeration. Record pagination cursors and terminal pages, database snapshot consistency, and recursive tree completeness.

## Partition and checkpoint strategy

- Partition database exports by table and stable key range; record exact bounds and counts.
- Partition source code and assets by complete path prefixes or manifest pages.
- Partition build output by route family and artifact class.
- A checkpoint is reusable only when source digest, partition bounds, extractor version, and mapping version match.
- Persist completed partition manifests atomically. Retry a failed partition independently; do not mark the entire source complete.
- Never silently skip a corrupt file, malformed row, unsupported encoding, or oversized artifact. Emit an exception with locator and digest.

## IR and mapping review

- Validate source-key uniqueness and stable target-ID allocation.
- Preserve raw values, normalized values, and provenance separately.
- Exercise null, empty, zero, false, absent, malformed, duplicate, and conflicting values in fixtures.
- Define per-field source precedence; never apply a global source priority.
- Resolve relationships by source keys/crosswalks, not slugs or labels.
- Mark every field mapping and every component/route/asset mapping with a disposition and reviewer.
- Quarantine ambiguous or conflicting records; do not select a convenient value silently.

## Markdown generation checks

- Use the canonical storage contract and schema version.
- Generate records in deterministic order and stable paths.
- Keep raw legacy payloads namespaced and bounded; large binary assets remain external objects with digests.
- Generate relationships/indexes from canonical IDs.
- Do not place executable legacy code in Markdown.
- Do not commit raw exports, credentials, personal data, unlicensed media, or unredacted debug logs.

## Reconciliation checks

- [ ] Record totals match by table/entity/status/locale, or every difference is explained.
- [ ] Field-level comparisons account for normalization and null/empty semantics.
- [ ] All required foreign keys and relationship edges resolve.
- [ ] Taxonomy memberships and hierarchy/order match.
- [ ] Routes, aliases, redirects, canonical URLs, and page templates map.
- [ ] Every component, widget, menu, footer item, icon, ad implementation and placement is accounted for.
- [ ] Media checksums, variants, dimensions, and references reconcile.
- [ ] SEO, metadata, breadcrumbs, sitemap and RSS reconcile.
- [ ] Representative pages and edge states are rendered and compared.
- [ ] Re-running from the same pinned inputs produces zero canonical-output drift.

## Exception severity and disposition

| Severity | Examples | Required disposition |
|---|---|---|
| Critical | Missing article body/identity, broken required relation, route loss, critical page/ad behavior lost | Blocks acceptance; owner resolution or explicit approved waiver |
| High | Missing media variant, unknown template condition, incomplete taxonomy mapping | Blocks affected scope unless explicitly accepted with impact |
| Medium | Non-critical metadata mismatch, inaccessible low-use widget state | Documented owner disposition |
| Low | Cosmetic discrepancy with no content/behavior impact | Record and schedule or accept with rationale |

Every exception has a unique ID, exact source locator, target candidate, evidence, impact, owner, state, and resolution proof.

## Run report

The final report includes run ID and exact target/source SHAs or snapshot digests; source inventory counts and enumeration evidence by surface; extracted/failed/skipped/ambiguous counts by partition and entity type; mapping coverage by field and component family; relationship integrity and orphan counts; asset and route reconciliation totals; exception totals by severity and blocking state; determinism result, test commands, tool versions, output digests; non-covered sources and unobserved runtime conditions; acceptance state and exact gates passed/blocked.

Allowed states: discovered, inventoried, extracted, normalized, generated, reconciled, accepted. Never collapse these into "done".
