# ADR-006: Source-aware, loss-aware, idempotent migration

- **Status:** Accepted migration policy
- **Date:** 2026-12-12

## Context

The legacy database is not the only source of site behavior. Some navigation, footer, advertising, template, and component configuration exists in source code; the public build captures only one published snapshot.

## Decision

Extract from relational data, full application source, build output, static assets, and relevant configuration. Inventory every source field and implementation, assign an explicit mapping disposition, preserve provenance, reconcile by source identity and rendered behavior, and record unresolved values as exceptions. The same pinned inputs and mapping version must produce stable IDs and deterministic outputs.

## Alternatives considered

- **Migrate only public build files:** rejected because drafts, hidden metadata, runtime behavior, and code-defined values may be absent.
- **Migrate only database rows:** rejected because hardcoded presentation and behavior would be lost.
- **Best-effort conversion without loss accounting:** rejected because silent omissions cannot be audited or repaired.

## Consequences

- Migration has distinct inventory, extraction, normalization, reconciliation, and acceptance gates.
- Some source fields may remain in a raw legacy namespace until semantics are understood.
- Unresolved critical exceptions block acceptance.
- Reports must identify exact source revisions and tool/mapping versions.

## Validation

Compare counts, field values, keys, relationships, assets, routes, templates, menus, icons, ads, SEO, and representative rendered pages. Demonstrate idempotent reruns.
