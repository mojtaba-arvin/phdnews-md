# ADR-007: Generated read models for performance

- **Status:** Accepted target direction
- **Date:** 2026-12-12

## Context

Git/Markdown is optimized for authoring, review, and version history, not high-volume query execution or full-text search on every request.

## Decision

Generate deterministic read models from a pinned repository revision. Suitable outputs include ID/path maps, route and taxonomy indexes, relationship adjacency maps, JSON/JSONL bundles, optional SQLite, and a dedicated full-text search index. Runtime consumers use these projections or validated records.

## Alternatives considered

- **Parse the full repository per request:** rejected as the default because it repeats work and increases latency.
- **Keep a separately edited relational database:** rejected because it creates dual-write and consistency problems.
- **Mandate SQLite:** rejected because workload and deployment constraints may vary.

## Consequences

- Projection generation and validation are part of the build pipeline.
- Every projection must identify its source commit and generator/schema versions.
- Rebuilds must be deterministic; incremental builds must be equivalent to clean builds.
- SQLite may be introduced as a derived artifact without changing canonical ownership.

## Validation

Benchmark cold and incremental builds, route lookup, relationship traversal, full-text search, memory, artifact size, and clean rebuild equivalence before selecting a production projection set.
