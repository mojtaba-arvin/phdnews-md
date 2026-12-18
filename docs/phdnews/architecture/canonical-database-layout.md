# Canonical Markdown database layout

The product is a Git-based Markdown database, not a website renderer. Under ADR-008, the clean canonical store is `database/`; the top-level `content/` and `relationships/` trees are retained migration/extraction outputs until curated import and cutover.

## Existing extraction outputs (not the clean database)

| Path | Record type | Source identity |
|---|---|---|
| `content/taxonomies/categories/*.md` | Extracted category draft | Pinned Build URI locator |
| `content/taxonomies/tags/*.md` | Extracted tag draft | Pinned Build URI locator |
| `content/articles/*.md` | Extracted article record | Pinned Build permalink key |
| `content/discussions/*.md` | Extracted discussion entry (root or reply) | Pinned Build permalink key |
| `content/authors/*.md` | Extracted author candidate | Explicit JSON-LD Person `@id` |
| `content/documents/*.md` | Extracted source-backed auxiliary record | Explicit source locator |
| `relationships/content/*.md` | Extracted typed relationship | Deterministic hash of typed endpoints and relation |

## Clean canonical database

Curated records are authored and validated under:

- `database/records/articles/`
- `database/records/authors/`
- `database/records/taxonomy/categories/`
- `database/records/taxonomy/tags/`
- `database/records/discussions/`
- `database/records/media/`
- separate presentation, navigation, advertising, design, and site-setting record families as their imports are accepted
- `database/relationships/`

The clean database uses YAML 1.2 frontmatter and renderer-neutral Markdown bodies. Current population is 219 curated tag records (five canary records plus 214 description-free records from taxonomy batch 001); 36 tags with HTML descriptions and all 13 categories remain held for semantic conversion and link reconciliation. Existing extraction records are not automatically copied into this tree. See [the database work plan](../database-work-plan.md), [the taxonomy canary](../taxonomy-canary.md), and [ADR-008](decisions/ADR-008-clean-database-separation.md).

## Generated indexes and evidence

- `generated/relationships/forward-index.json`
- `generated/relationships/reverse-index.json`
- `generated/relationships/adjacency-index.json`
- `generated/relationships/taxonomy-membership-by-source.json`
- `generated/relationships/taxonomy-membership-by-target.json`

The taxonomy membership indexes include all four membership edge types: `has_article`, `tag_reference`, `has_topic`, and `has_reply`. This preserves category/tag associations with articles as well as tag associations with discussion topics and replies.
- `migration/reports/author-identity-candidates.jsonl`
- `migration/reports/canonical-database-exceptions.jsonl`
- `migration/reports/canonical-database-promotion.json`

## Extraction identity rules

The following rules describe existing migration/extraction records only; they are not automatically the clean database identity policy. The clean database uses its versioned canonical ID namespace and retains source IDs as aliases/provenance.

Repository-local IDs are deterministic identities for the extraction output. Article and discussion IDs are derived from pinned Build permalink keys; taxonomy IDs retain their validated URI-derived IDs; author IDs are derived only from explicit JSON-LD Person URIs.

None of these values is asserted to be a WordPress database primary key. The 204 author GraphQL field occurrences that lack stable user IDs remain unresolved candidate evidence. Display names are never used as joins. The special discussion container is modeled as a source-backed auxiliary record because its body is absent from the pinned Build payload.

## Reproducible commands

- `make migration-database-promote` regenerates preserved extraction outputs from pinned Build evidence; it does not populate the clean database.
- `make database-check` validates the clean database and checks extraction-output reproducibility.
- `make extraction-content-validate` separately checks the preserved extraction tree.
- `make test` runs the repository's local unit suite.

A promotion with unresolved relationship endpoints or failed referential-integrity checks exits non-zero. GitHub Actions remain disabled by repository-owner policy.
