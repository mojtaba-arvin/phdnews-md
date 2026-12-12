# ADR-001: Git and Markdown as the canonical source of truth

- **Status:** Accepted target direction
- **Date:** 2026-12-12

## Context

The project is replacing a relational content database with a Git-based database. The result must be human-readable, reviewable, versioned, portable, and suitable for editorial and presentation configuration.

## Decision

Store canonical entities as structured Markdown records with YAML frontmatter and typed content blocks. Git history is the change/audit history. JSON indexes, SQLite, search indexes, and API payloads are generated projections only.

## Alternatives considered

- **Relational database as canonical:** rejected because it does not meet the requested Git-native authoring and review model.
- **JSON/YAML documents only:** viable for configuration, but less suitable than Markdown for long-form editorial content and mixed prose/structured blocks.
- **Markdown parsed on every request:** rejected as a default runtime architecture because repository-wide parsing and relationship resolution are inefficient for request paths.

## Consequences

- A parser, schema validator, reference resolver, and deterministic projection builder are required.
- Git merge conflicts and repository size become operational concerns.
- Large binary media may require LFS or external content-addressed storage.
- Generated artifacts must never become an independent source of truth.

## Validation

Prove deterministic builds from clean checkouts, incremental updates, stable identity, and projection equivalence. This ADR does not claim that those tools are already implemented.
