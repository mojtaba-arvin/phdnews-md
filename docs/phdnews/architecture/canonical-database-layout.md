# Canonical Markdown database layout

The migration product is a Git-based Markdown content database. It is not a website renderer.

## Generated canonical records

| Path | Record type | Source identity |
|---|---|---|
| `content/taxonomies/categories/*.md` | Category | Pinned Build URI locator |
| `content/taxonomies/tags/*.md` | Tag | Pinned Build URI locator |
| `content/articles/*.md` | Article | Pinned Build permalink key |
| `content/discussions/*.md` | Discussion entry (root or reply) | Pinned Build permalink key |
| `content/authors/*.md` | Author | Explicit JSON-LD Person `@id` |
| `content/documents/*.md` | Source-backed auxiliary record | Explicit source locator |
| `relationships/content/*.md` | Typed relationship | Deterministic hash of typed endpoints and relation |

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

## Identity rules

Repository-local IDs are deterministic identities for this Markdown database. Article and discussion IDs are derived from pinned Build permalink keys; taxonomy IDs retain their validated URI-derived IDs; author IDs are derived only from explicit JSON-LD Person URIs.

None of these values is asserted to be a WordPress database primary key. The 204 author GraphQL field occurrences that lack stable user IDs remain unresolved candidate evidence. Display names are never used as joins. The special discussion container is modeled as a source-backed auxiliary record because its body is absent from the pinned Build payload.

## Reproducible commands

- `make database-promote` generates canonical records and indexes.
- `make database-check` compares the generated output byte-for-byte without writing.
- `make test` runs the repository's local unit suite.

A promotion with unresolved relationship endpoints or failed referential-integrity checks exits non-zero. GitHub Actions remain disabled by repository-owner policy.
