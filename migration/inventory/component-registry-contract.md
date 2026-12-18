# Component registry and page call-graph contract

**Status:** Inventory contract; not a claim that the semantic registry is complete.

## Pinned evidence

- Legacy source commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- The source inventory contains 160 files: 71 general components, 16 ad/support components, 10 core helpers, 17 hooks, 1 page, 13 templates, and 32 SCSS files.
- Preserved snapshots include all 13 templates, all 14 ad implementations, and the reviewed component/runtime subsets.
- Static dependency evidence currently records 87 component JavaScript nodes, 272 local component-import edges, 131 external imports, 13 template nodes, and 97 template-import edges.
- The active local import graph has zero unresolved local imports. Four per-component SCSS imports are commented out and must not be counted as active edges.
- Static imports are not proof of runtime execution or route-level rendering. Conditional branches and dynamic component selection need separate evidence.

## Registry record contract

Each active component or hook must have one registry record with these fields:

| Field | Requirement |
|---|---|
| `id` | Stable, repository-local identifier; do not derive identity from mutable display text. |
| `kind` | `component`, `hook`, `template`, `helper`, or `ad_component`. |
| `source_path` | Exact path in the pinned source tree. |
| `source_commit` | Immutable source commit used for inspection. |
| `source_blob_sha` | Git blob SHA for the inspected source file. |
| `lifecycle` | `active`, `inactive_commented`, `orphan_candidate`, or `unknown`. |
| `exports` | Exported symbols and default/named export distinction. |
| `props_contract` | Observed props, defaults, requiredness, and source evidence; use explicit unknowns. |
| `data_dependencies` | GraphQL/static query, hook, context, site metadata, and external data dependencies. |
| `conditions` | Observed conditional branches and their predicates; do not invent predicate semantics. |
| `side_effects` | Network, DOM, storage, navigation, analytics, event, or lifecycle effects. |
| `states` | Loading, empty, error, success, and fallback states where observed. |
| `accessibility` | Keyboard, focus, labels, semantics, and known gaps. |
| `style_refs` | SCSS/module/font/icon references, with source locations. |
| `callers` | Exact source-level inbound references, each with path and symbol/location evidence. |
| `routes` | Route/template reachability evidence; distinguish direct, transitive, conditional, and unresolved. |
| `review_status` | `unreviewed`, `source_reviewed`, `behavior_verified`, or `exception`. |
| `exceptions` | Explicit unresolved evidence, unavailable dependencies, or reason for exclusion. |

A field that cannot be established from the pinned source must be marked unknown or recorded as an exception. Never infer WordPress identities, production behavior, or a route caller solely from a filename or static import.

## Call-graph semantics

Maintain separate edge classes rather than flattening all references:

1. `imports`: active local source import.
2. `template_imports`: template-to-component/helper import.
3. `renders`: JSX/component invocation proven by source inspection.
4. `dynamic_selection`: runtime-selected component with the selector and candidate set recorded.
5. `data_dependency`: hook/query/context dependency.
6. `style_dependency`: stylesheet/font/icon dependency.

Every edge records source path, source blob SHA, symbol or selector, and source location. An import edge alone does not establish that a component is rendered on a route. Route reachability is `direct`, `transitive`, `conditional`, `entry_point`, `orphan_candidate`, or `unknown`.

## Coverage and validation gates

- The inventory validator must compare registry entries to the pinned 71-component and 17-hook source lists; count equality alone is insufficient.
- Every inventoried item must be either reviewed or carry an explicit exclusion/exception rationale.
- Duplicate IDs, missing source paths, stale blob SHAs, invalid lifecycle values, and edges to absent registry IDs are errors.
- Commented-out imports/usages must be classified inactive, not active.
- Orphan candidates are preserved until historical/runtime evidence is sufficient; they are not automatically deleted.
- A graph validator must reject unresolved active local imports while separately reporting conditional and dynamic references it cannot prove.
- Generated registry and graph outputs must be deterministic from the pinned source inventory and snapshots.

## Current completion boundary

This document formalizes the record and graph contract for issue #142. It does **not** claim that the 71 components and 17 hooks have been semantically reviewed, that all routes have a verified runtime call graph, or that validators/tests have run. Those remain explicit acceptance work.