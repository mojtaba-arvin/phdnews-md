# PhDNews migration preflight — 2026-12-12

**State:** preflight recorded; extraction has not started.  
**Protocol:** `docs/phdnews/migration/extraction-model.md` v1.0  
**Run ID:** `phdnews-preflight-20261212-001`

## Purpose and boundary

This checkpoint records the live state and evidence established before migration. It is not a content extraction, database export, complete semantic inventory, or acceptance decision. No legacy records have been converted to Markdown.

## Target repository

- Repository: `mojtaba-arvin/phdnews-md` (private)
- Default branch: `main`
- Audited base commit: `f821ab4f761f78944ba4097865f969577102c40c`
- Existing architecture and extraction protocol are present.
- PR [#2](https://github.com/mojtaba-arvin/phdnews-md/pull/2) is merged; Issue #1 is closed.
- The extraction Skill and its templates are present and repository-owned.
- No migration run manifest, source inventory, checkpoint, extractor implementation, IR output, field ledger, relationship ledger, or migrated content was found at the audited base.
- Three branches were listed: `main`, `docs/issue-1-architecture-documentation`, and `docs/issue-1-phdnews-architecture`. The two documentation branches were not modified or deleted.

## Legacy repository pin

- Project: `p1458/phdnews`, GitLab project ID `32649120` (private)
- Default branch: `main`
- Source commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Secondary branch: `master`, commit `31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- The source repository and its recursive tree are accessible through the connected GitLab account.
- The complete recursive `main` tree returned 3,122 entries: 947 trees and 2,175 blobs.
- The `gatsby-site/src` subtree returned 170 entries: 10 trees and 160 blobs (128 JavaScript and 32 SCSS files).
- The source tree includes 88 component files, 13 template files, and 14 distinct files under `src/components/ad/`.
- The Gatsby app declares Gatsby 3.14.x and WordPress source integration. Its `package.json` uses semver ranges; no app-level package lock was found. The only lockfile found is a nested plugin `yarn.lock`, so exact historical dependency resolution is not established.

## Public build pin and enumeration

- Build location: `gatsby-site/public`
- Build-associated branch/commit: `master` / `31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Public directory tree object reported by GitLab: `e1a749add4120ffbee1d12fadfdf81b75d344d9a`
- Recursive public tree: 2,798 entries, 906 trees and 1,892 blobs.
- Blob extensions include 435 JSON, 423 HTML, 930 XML, 50 JavaScript, 31 source maps, and other static files.
- The public subtree was enumerated on both `main` and `master`; path and Git object IDs matched for every returned entry.
- This is a repository-embedded build snapshot. It is not proof of a separate production database snapshot or of current live-site behavior.

## Access gaps and risks

### Relational database / WordPress data

No SQL, dump, backup, SQLite, or database file was found in the enumerated Git tree. No `.env` or `wp-config` file was found. The source config resolves the WordPress GraphQL URL from `WPGRAPHQL_URL`, falling back to `http://192.168.1.3:8080/graphql`. This is a private-network address and is not reachable through the current GitLab/GitHub connector context. Server liveness was not tested. Therefore database schema, rows, foreign keys, custom/plugin tables, and live WordPress values remain inaccessible pending a safe export or an authorized reachable endpoint.

### GraphQL

No standalone `.graphql` or `.gql` files were found. Operations are embedded in JavaScript template literals. A GitLab content search for `graphql`` returned 28 matches (search hits, not a deduplicated operation inventory). The remote schema/introspection and query results have not been acquired.

### Runtime and external integrations

No controlled runtime observation has been performed. Source configuration identifies external integration leads including `https://api.phdnews.workers.dev/comments/`, `https://phdnews.github.io`, analytics, and Microsoft Clarity. Their current availability, data, and behavior have not been tested.

## Current coverage state

| Surface | Preflight result | What remains |
|---|---|---|
| GitLab source repository | Available; full recursive tree enumerated and pinned | Semantic file inventory, hashes, dependency/import mapping |
| Gatsby/React source | Available; source subtree enumerated | Full component/template/behavior extraction |
| Public build | Available; full recursive tree enumerated and pinned | Route/page-data/HTML/RSS/sitemap parsing and reconciliation |
| GraphQL operations | Partial; inline query search located | Complete operation inventory, schema and result snapshot |
| Relational database | Inaccessible from current execution context | Consistent schema + data export, including custom/plugin tables |
| Assets and styles | Files enumerated in source/build trees | Asset metadata, SHA-256, dimensions, variants, usage graph, design tokens |
| Navigation and advertising | Source leads identified; 14 ad files enumerated | Item-level behavior, conditions, placements, menu hierarchy and order |
| Runtime behavior | Not observed | Authorized isolated runtime and reproducible observation cases |
| Canonical Markdown migration | Not started | Blocked until discovery/inventory gates and required source access are resolved |

## Next execution steps

1. Obtain a consistent, access-controlled WordPress database export (schema, all relevant tables, keys, row counts, status/null distributions) or provide an authorized endpoint reachable from the extraction environment.
2. Acquire GraphQL schema/introspection and query results from the same declared snapshot where possible.
3. Build item-level inventories for every source file, component, template, GraphQL operation, public route/artifact, asset, style, integration, and behavior.
4. Store raw sensitive exports outside Git/CI; commit only safe manifests, hashes, schemas, and redacted evidence.
5. Implement deterministic, resumable source adapters and IR only after the discovery/inventory gates are evidenced.

## Explicit non-claims

- No database records, articles, comments, categories, tags, menus, ads, or media have been migrated.
- The 14 ad files are distinct source files, not proof of 14 unique placement types or runtime behaviors.
- The 2,798 public-build tree entries and 3,122 repository tree entries are different populations.
- The database is not asserted to be offline; only its configured private-network endpoint and absence of an export are established.
- No acceptance gate has passed based on this preflight alone.
