# Historical source analysis (not a delivery requirement)

**Scope decision:** This repository's deliverable is a Git-based Markdown content database. A website renderer, page composer, route runtime, browser rendering, or visual parity implementation is explicitly out of scope and is not required for database completion.

The inventory below may be retained as source evidence to understand how the legacy site consumed content and configuration. It must not be interpreted as a requirement to rebuild Gatsby or any other website runtime.

# Legacy dynamic-page renderer observations

**Status:** Historical reference only; implementation intentionally not planned.

## Immutable evidence pins

- Gatsby source: `p1458/phdnews@1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Public Build: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- Route/page-data inventory: 421 paths.
- Gatsby templates: 13 preserved source snapshots.
- Page-generation utilities: five preserved source snapshots.
- Combined static and public-build inventory: 1,910 paths; this is not a route count or media count.

## Composition model

A rendered route is resolved through the following stages:

1. **Route match:** match the exact path or a declared parameterized pattern using deterministic precedence. Reject ambiguous matches.
2. **Route family:** identify the source generator and template family. Keep generator rules and page context separate from presentation layout.
3. **Data binding:** resolve only declared record IDs, typed relations, route parameters, locale, site settings, and approved query projections. Missing required data must produce an explicit state, not an implicit empty object.
4. **Layout selection:** select a versioned layout and named regions. A page may omit regions; the renderer must not assume every page has the same slots.
5. **Component composition:** instantiate versioned component definitions in source-observed order, with validated props and typed children.
6. **Visibility and responsive evaluation:** evaluate only versioned, source-evidenced predicates. Unknown predicates fail closed for privileged or monetized content.
7. **SEO and metadata:** apply explicit precedence among route/page overrides, content metadata, and site defaults.
8. **Output and evidence:** emit deterministic HTML/render metadata plus a route-level comparison record against the pinned Build.

The renderer must not execute JavaScript stored in Markdown, evaluate arbitrary expressions, or silently substitute an unsupported component.

## Source-observed route families

The five legacy page-generation utilities define distinct route behavior:

| Generator | Observed route family | Important preservation rule |
|---|---|---|
| `create-posts.js` | Individual post routes and `/shared/{permalinkKey}/` | Preserve post query and page context; shared landing pages are a distinct route projection. |
| `create-comments.js` | `/status/{permalinkKey}/` | Preserve discussion/status context and reply/thread relationships. |
| `create-topics.js` | `/topics/` and `/topics/page/{n}/` | Preserve pagination and topic-specific filtering. |
| `create-tags-archive.js` | Tag archives with post/topic/reply pagination | Preserve archive subtype and pagination context. |
| `create-cats-archive.js` | Category index and separate post/topic/reply archives | Preserve excluded category slugs and archive subtype rules. |

The category generator excludes `uncategorized`, `topics`, `news`, `articles`, `sponsored-content`, `phdtest`, and `phdtest-1401` from its used-category query. The special `topics` post slug is not an ordinary post route; it is a discussion-container target. These rules must remain explicit and testable.

The 13 template snapshots and the preliminary lexical GraphQL field inventory are inputs, not proof that all nested query/fragment semantics have been reconstructed. Query field closure and external schema introspection remain outstanding.

## Required route manifest

Each route manifest row must include:

- normalized route and source Build path;
- source generator, template, and route-family identifier;
- route parameters and pagination values;
- source page-data path and pinned Build blob SHA;
- content/data binding identifiers and field projection version;
- layout ID/version and ordered region/component-instance IDs;
- SEO/canonical metadata provenance;
- expected render state (normal, empty, missing-data, not-found, or explicit exception);
- comparison status and machine-readable difference categories.

Route identity must not be inferred from display title or mutable slug alone. Preserve exact source path and source payload provenance.

## Component and layout compatibility

Component definitions and their validation rules are specified in `migration/inventory/component-registry-contract.md`. The renderer must verify component ID/version, props schema, slots, required data, supported bindings, accessibility contract, and responsive capabilities before rendering.

An unresolved component, unsupported schema version, invalid prop, or unknown required binding must be a validation error. A deliberately unsupported legacy component must be listed as a route-scoped exception with source evidence; it must not be silently omitted.

## Determinism and test gates

- Same pinned route manifest, canonical records, schemas, and renderer version must produce identical output and digest.
- Route matching must test exact-vs-pattern precedence and ambiguous collisions.
- Generator tests must cover excluded slugs, pagination boundaries, special discussion-container routes, and each archive subtype.
- Composition tests must cover ordered regions, nested components, missing/extra props, unsupported versions, missing data, empty states, and conditional visibility.
- Reverse validation must compare every inventoried route to the pinned Build and report exact coverage, not a sampled subset.
- Differences must distinguish expected dynamic fields from structural, content, metadata, ordering, asset, and accessibility mismatches.

## Current completion boundary

This document defines the renderer contract and records source-observed route families. It does not claim that all 421 routes have been assigned a final composition, that all 13 templates have complete query semantics, or that browser rendering/reverse comparison has run. Those are not acceptance work for the Markdown database and must not block database completion.