# Navigation and icon canonical promotion plan

## Scope and pinned evidence

This work is limited to the renderer-independent Markdown database. Gatsby source files and the public Build are immutable evidence inputs; Gatsby is not a runtime target.

Pinned inputs:
- Source repository: `p1458/phdnews`
- Source commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Public Build commit: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`

The checked-in evidence currently establishes:
- 24 active `NavItem` call sites.
- Four staged menu records under `content/menus/`: primary, footer, header-social, and footer-actions.
- 154 icon-font glyph mappings in `migration/inventory/assets/icon-font-glyph-map.csv`.
- 68 used icon classes; 154 source glyph mappings total.
- Source-derived navigation inventory in `migration/intermediate/navigation-structure.json`.
- Route and source-blob checks in `migration/reports/navigation-ad-placement-validation.json`.

## Current boundary

The menu and icon records currently visible under `content/menus/` and `content/icons/` are in the legacy migration/extraction tree. They are not yet canonical records under `database/records/`. The clean database currently has record families for articles, authors, discussions, media, and taxonomy; navigation and icons must not be counted as promoted merely because staged records exist.

## Promotion requirements

1. Revalidate the source and Build pins before generating output.
2. Parse the four staged menu records and 154 icon records through the repository's existing parser; do not copy JSON-frontmatter documents verbatim into the YAML-first canonical database.
3. Promote menu records into `database/records/navigation/menus/` and icon records into the canonical design/icon family selected by the entity model. Preserve stable IDs.
4. Promote the semantic icon map as a typed record and preserve the original CSS class, glyph codepoint, glyph, and source occurrence count.
5. Generate typed relationships for menu destinations, menu parents, and icon usage. Do not infer a destination from a label or display title.
6. Validate all 24 active call sites, all menu item parent references, ordering, visibility states, all 68 used icon classes, and the complete 154-glyph mapping.
7. Verify every internal destination against the pinned 421 Build route paths. Unresolved or ambiguous targets remain explicit migration exceptions.
8. Add deterministic dry-run, write, and check modes. Refuse to overwrite curated canonical records.
9. Run schema validation, reference validation, deterministic rebuild, and the full repository test suite before promotion is considered complete.

## Known source behavior to preserve

- The six active top-navigation entries and three commented-out entries are distinct states.
- Footer active and inactive groups must retain their source order and visibility.
- The `NavItem` behavior includes exact-path matching, nested anchor behavior, active-path matching, title fallback, and complete icon-class rendering. These are source behavior notes, not an instruction to reintroduce Gatsby.
- Unknown or ambiguous icons must never silently map to a different glyph.
- Runtime-only controls (menu/options toggles, back, refresh, share, copy-link, newsletter, PWA install, and footer actions) must remain typed actions or explicit source-evidence exceptions; they are not ordinary navigation destinations.

## Completion evidence

The navigation work is complete only when canonical YAML records and typed relationships exist under `database/`, generated indexes are deterministic, all source-backed destinations and icon mappings are accounted for, and validators/tests pass on the exact PR head. A staging report or an inventory count alone does not satisfy this gate.


## Promotion result

The deterministic canonical promoter is implemented in `scripts/promote_clean_navigation.py` and is run by the canonical database workflow. Its pinned inventory and validation results are:

- Four canonical menu records containing all 47 source-derived items (9 primary, 28 footer, two header-social, and eight footer-action items).
- All 24 active `NavItem` call sites represented with their source item path and the source active-path matching rule retained.
- Visibility preserved as 40 active items and seven commented-out items.
- All 34 internal menu destinations checked against the exact 421-file Build route manifest; no route-path exceptions remain.
- 154 canonical icon records, one 154-entry icon map, and 193 typed relationships; all 68 used icon classes resolve to their exact source-backed icon record.
- Canonical `page:home` and `page:topics` records now resolve all ten home/topics destinations. The promoter emits 34 typed destination relationships and deterministically retires only the ten superseded navigation-target exceptions; no destination or icon exceptions remain.
- One duplicate sibling-position group was normalized in stable extraction order; original positions remain in `legacy.source_position`.
- Canonical schema/reference validation and deterministic promotion checks pass. The renderer-neutral projection tests cover nested menus, unresolved destinations, conditional visibility, and source active-path matching. The helper emits a typed tree and is not a website renderer.

The source `content/` extraction records and pinned source snapshots remain unchanged.
