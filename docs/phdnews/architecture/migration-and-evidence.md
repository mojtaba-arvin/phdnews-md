# Legacy extraction, migration, and evidence contract

**Status:** Proposed migration method. No claim is made here that the full migration has already run.

## 1. Source classes and authority

| Source | What it can prove | Important limitations |
|---|---|---|
| Relational database/export | Stored records, keys, columns, taxonomy, relationships, stored metadata | May omit code-defined presentation and runtime behavior |
| Gatsby/React source | Component contracts, hardcoded menus/footer/ads, templates, styles, conditional behavior | Source code may depend on APIs/build-time plugins and environment |
| Public build | Published routes, page-data, rendered HTML, static assets, sitemap/RSS | Only represents a build snapshot; may omit drafts, private records, runtime states |
| Static assets | Actual images, fonts, icons, backgrounds, media variants | Usage/rights may require source references |
| Build/config files | GraphQL schema, plugin configuration, route generation, environment-dependent behavior | Secrets must not be copied; unavailable env values remain unknown |

Use all source classes together. The public `gatsby-site/public` directory is not a sufficient migration source by itself.

## 2. Inventory requirements

Produce immutable inventory artifacts for:
- Database tables, columns, constraints, indexes, row counts, primary/foreign keys, and representative/null distributions.
- Every content record and taxonomy value, including unpublished/archived states where accessible.
- Source tree files, templates, components, widgets, ad implementations, navigation definitions, hardcoded content, CSS/SCSS, fonts, icon libraries, static assets, and Gatsby configuration.
- Built routes, page-data files, HTML, sitemap, RSS, media files, and route-to-content mappings.
- External integrations and environment-dependent behavior, recording only names/contracts—not secret values.

Each inventory records source repository/ref/commit, extraction timestamp, tool version, and hashes.

## 3. Field mapping

Every source field receives one explicit disposition:
- **Direct:** same meaning and representation.
- **Transform:** deterministic conversion with named/versioned rule.
- **Split/Merge:** one source field maps to multiple targets or vice versa, with a reversible mapping where possible.
- **Derived:** computed from source facts; record formula and inputs.
- **Retained raw:** preserved in a namespaced legacy payload pending semantic mapping.
- **Excluded:** intentionally not migrated, with reason and approval.
- **Unavailable:** source did not provide the value.
- **Ambiguous:** conflicting or unclear source evidence; quarantine for review.

Never use a generic “ignored” bucket without an itemized record and reason.

## 4. Provenance envelope

Every migrated record must trace to source system, source primary key, source table/file/path, source revision/snapshot digest, extraction run ID, mapping-rule version, extraction timestamp, and transformation notes. Preserve source values where transformations normalize formats, timestamps, HTML, URLs, or identifiers.

## 5. Reconciliation

Compare source and target by stable source identity, not only total counts. Reconcile:
- record counts by type/status/locale;
- primary keys and duplicate identities;
- every foreign key and relationship cardinality;
- taxonomy hierarchy and content memberships;
- media files, variants, checksums, and references;
- all legacy routes and route aliases;
- page templates/layouts/components and their instances;
- menu tree, icon mapping, footer links, and social links;
- every ad implementation, creative, placement, schedule, and visibility rule;
- SEO fields, canonical URLs, structured data, breadcrumbs, sitemap and RSS;
- comments/replies and parent-child structure.

A count match is necessary but not sufficient. Compare field-level values and route/render outputs. Record expected differences and unresolved exceptions.

## 6. Behavior capture

For each legacy component/template, document inputs, output structure, props/defaults, data dependencies, conditional rendering, responsive behavior, interactions/events, accessibility behavior, side effects, and error/empty states. Use source code plus built HTML/page-data and, where possible, controlled runtime observations. Hardcoded values are data candidates, not automatically target defaults.

The previously observed source inventory includes React/Gatsby components for navigation and footer, widgets, multiple page templates, SCSS/style modules, FontAwesome/icon assets, and at least 14 ad component implementations. These are investigation leads, not a completed component census; the exact list and evidence links must be stored in generated inventory artifacts.

## 7. Idempotency and reruns

The same immutable source snapshot plus the same mapping version must produce byte-identical canonical records and reports, apart from explicitly isolated run metadata. A rerun must not duplicate entities, change IDs, or reorder content nondeterministically. Persist a source-key-to-target-ID map and content digests.

## 8. Exceptions and loss accounting

Every unresolved or excluded value is an exception record with source identity, target entity/field, severity, evidence, reason, owner, disposition, and resolution state. Critical loss (missing article body, route, media, relationship, ad behavior, or presentation contract) blocks migration acceptance unless explicitly waived with a documented decision.

## 9. Acceptance gates

1. **Inventory complete:** all agreed source surfaces are enumerated and hashed.
2. **Mapping complete:** every source field and source component has a disposition.
3. **Extraction complete:** all in-scope records/assets are extracted.
4. **Structural integrity:** schemas, uniqueness, references, hierarchies, and media checks pass.
5. **Semantic reconciliation:** counts and field-level comparisons meet agreed tolerances; all differences are explained.
6. **Presentation coverage:** every legacy route/template/component/menu/icon/ad has a target mapping or explicit exception.
7. **Reconstruction:** representative pages and edge cases render with expected structure, content, responsive behavior, and SEO.
8. **Reproducibility:** a clean checkout regenerates projections and reports deterministically.
9. **Operational readiness:** performance, repository size, security, rights, and maintenance costs are measured.

No stage is complete merely because files were generated. Publish the exact source SHA, target SHA, extraction tool version, reports, and unresolved exception count.


## Executable extraction protocol

The detailed, versioned [PhDNews extraction model](../migration/extraction-model.md) defines source pinning, item-level inventory, adapter boundaries, the intermediate representation, field and relationship ledgers, checkpoints, exceptions, reconciliation metrics, privacy boundaries, and phase gates. The reusable [PhDNews Legacy Extraction Skill](../../../.agents/skills/phdnews-legacy-extraction/SKILL.md) operationalizes that protocol. Templates for inventories, mappings, exceptions, and run manifests live with the Skill.
