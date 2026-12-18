# ADR-008: Separate curated Markdown database from migration extraction

- **Status:** Accepted
- **Date:** 2026-12-18

## Context

The current repository contains Markdown records generated from pinned Gatsby public-build evidence. Those records are valuable migration outputs, but their Markdown extension alone does not make them a clean editorial database. Representative records use JSON-formatted frontmatter, retain large raw GraphQL/page-data projections under legacy namespaces, and preserve legacy HTML bodies. The current content CLI is rooted at the top-level `content/` directory and serializes JSON frontmatter.

The product direction no longer includes Gatsby as a required runtime or renderer. Future consumers may include Fastfeed/Astra or other systems, but the canonical data must remain independent of all consumers.

## Decision

1. Establish `database/` as the clean canonical Markdown database.
2. Treat existing top-level `content/`, `relationships/`, and generated promotion artifacts as migration/extraction outputs until record families pass explicit reconciliation and cutover gates.
3. Preserve source evidence and provenance; do not delete, overwrite, or silently reinterpret extracted records during normalization.
4. Use safe YAML 1.2 frontmatter and renderer-neutral Markdown with versioned declarative blocks for canonical records.
5. Keep editorial domain, taxonomy, discussion, media, presentation configuration, navigation, advertising, design, site settings, relationships, and migration evidence as distinct but linked models.
6. Keep renderer implementations and executable code outside the database.
7. Make all consumer/build integrations read a pinned database revision and never write renderer-specific data back into canonical records.
8. Gatsby compatibility is not an acceptance criterion. Fastfeed/Astra integration is a separate consumer adapter.

## Consequences

- Existing extraction success and existing CI validation are not evidence that the clean database is complete.
- A versioned importer, parser/serializer, reconciliation ledger, reference validator, and conformance suite are required before bulk cutover.
- Current read/write tools must be retargeted to `database/` before they can be described as the clean database authoring interface.
- The migration must be staged by record family with explicit dispositions and rollback through Git history.

## Rejected alternatives

- Renaming or copying the existing `content/` tree and calling it clean: rejected because it retains extraction-shaped records and legacy payloads.
- Deleting raw legacy fields immediately: rejected because this would destroy source evidence before mapping decisions are complete.
- Designing canonical fields around Gatsby page-data or Fastfeed/Astra implementation details: rejected because it couples the database to a consumer.
