# PhDNews Markdown Database

A renderer-independent, Git-native Markdown database for PhDNews.

**The database is the product. A website framework or build system is only a consumer.** Gatsby is not a required runtime. Future consumers may include Fastfeed/Astra or other renderers without changing the canonical data model.

## Current status

The repository currently contains migration/extraction outputs and the initial schemas, relationship models, and content tooling. A clean canonical database is being built separately under [`database/`](database/). Existing top-level `content/` and `relationships/` records are retained as source-derived migration outputs until each family has been reconciled and imported. They must not be assumed to be clean canonical records.

See the [clean database work plan](docs/phdnews/database-work-plan.md), [database boundary](database/README.md), [entity model](database/ENTITY-MODEL.md), and [storage contract](database/STORAGE-CONTRACT.md).

## Principles

- Git and structured Markdown are the canonical source of truth.
- YAML 1.2 frontmatter carries stable identity, typed metadata, references, and provenance.
- Markdown bodies contain editorial prose and renderer-neutral declarative blocks.
- Stable IDs, not titles, slugs, URLs, or legacy keys, identify records.
- Relationships are explicit and validated.
- Migration evidence is preserved separately from curated canonical records.
- Generated indexes and exports are deterministic projections of a pinned commit.
- Renderers consume an exact database SHA; they do not define or mutate the canonical model.

## Repository areas

| Path | Responsibility |
|---|---|
| `database/` | Clean canonical database target and its contracts |
| `content/`, `relationships/` | Existing migration/extraction outputs pending reconciliation |
| `migration/` | Extraction evidence, mappings, reconciliation, exceptions, and reports |
| `schemas/` | Versioned record and relationship schemas |
| `scripts/`, `tools/` | Importers, parsers, validators, and projections |
| `generated/` | Reproducible derived indexes and exports |
| `tests/` | Unit, integration, and conformance tests |

## Development

Applying requires destination Contents:write, Workflows:write, Issues:write, and Pull requests:write.

Python 3 is required. Install test dependencies from `requirements-test.txt`.

```bash
make test
```

Existing migration-output checks remain available:

```bash
make database-check
make content-validate
```

These commands validate the current migration outputs and tooling; they do not certify that the clean database has been fully populated or accepted.
