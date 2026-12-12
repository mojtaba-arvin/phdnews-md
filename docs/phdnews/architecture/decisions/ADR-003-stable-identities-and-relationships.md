# ADR-003: Stable identities and explicit typed relationships

- **Status:** Accepted target direction
- **Date:** 2026-12-12

## Context

Names, slugs, routes, and display labels can change. Legacy database keys and permalink fields may also have distinct semantics. Implicit relationships inferred from folder names or text are fragile.

## Decision

Assign every entity an immutable stable ID. Preserve legacy keys and slugs as source identifiers/aliases. Represent cross-entity links as typed stable-ID references; use dedicated relationship records for many-to-many, ordered, attributed, or temporal edges.

## Alternatives considered

- **Slug as primary key:** rejected because editorial renames and localization change slugs.
- **Legacy numeric IDs as universal IDs:** rejected because IDs may collide across tables and couple the target to one source system.
- **Filename/path as identity:** rejected because records may move.

## Consequences

- A migration identity map and global uniqueness validation are required.
- Every internal reference must resolve to one expected entity type.
- Reverse indexes are generated from canonical relationships.
- Deletion and replacement need explicit referential-integrity policies.

## Validation

Test deterministic ID assignment across reruns, collision handling, path moves, slug changes, and relationship resolution.
