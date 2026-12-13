# Gatsby source semantics and runtime behavior inventory

## Source pin

- Repository: `p1458/phdnews`
- Commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Public build pin: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Machine-readable file inventory: `migration/inventory/gatsby-src-file-manifest.yaml`

## Enumerated source coverage

The complete `gatsby-site/src` tree contains 170 entries: 160 files and 10 directories. All files are individually recorded with Git blob IDs in the source manifest.

| Classification | Files |
|---|---:|
| UI components | 74 |
| Advertising components | 14 |
| Page templates | 13 |
| Content/presentation transforms | 10 |
| Runtime hooks | 17 |
| Styles and design system | 31 |
| Static routes | 1 |
| **Total** | **160** |

The 14 advertising components are a distinct inventory class; they must not be collapsed into a generic ad placeholder during migration.

## Page generation and route families

`gatsby-node.js` delegates page creation to five generators:

- `utils/create-posts.js`: individual post routes and `/shared/{permalinkKey}/` routes; post archive pagination is configured through site metadata.
- `utils/create-comments.js`: individual `/status/{permalinkKey}/` routes for comments/discussions.
- `utils/create-topics.js`: `/topics/` and paginated `/topics/page/{n}/` routes.
- `utils/create-tags-archive.js`: tag archives and associated post/topic/reply pagination.
- `utils/create-cats-archive.js`: category index and separate post/topic/reply archives. It excludes the slugs `uncategorized`, `topics`, `news`, `articles`, `sponsored-content`, `phdtest`, and `phdtest-1401` from its used-category query.

These are route-generation rules, not merely presentation hints. The underlying source queries and page contexts must be preserved in the mapping model. A preliminary lexical field/alias inventory for all 13 template query documents is recorded in `migration/inventory/graphql-template-field-inventory.yaml`. Nested field paths, fragment closure, complete schema types and server introspection are still pending.

## Observed navigation behavior

### `components/nav-item.js`

- A menu item carries title, hover title, path, current path, CSS class, icon class, active class, optional target element ID, and children.
- Exact current-path match with `toId` renders an in-page anchor.
- Exact current-path match without `toId` renders a button-like span that scrolls to the top.
- Non-exact match renders Gatsby Link, appending the target fragment when configured and setting navigation state `sts: true`.
- Active state also applies when current path includes the item path.
- Icons are rendered from `iconClass`; preserve the literal class mapping, not just an icon name guess.

### `components/layout.js` and `components/top-nav.js`

- Layout composes Header, TopNav, Breadcrumb, and Footer.
- Sticky navigation state is activated after scroll reaches 116 px.
- Home navigation and top navigation use smooth scrolling; route navigation carries state `sts: true`.
- TopNav has additional share/copy/navigation controls and local state; its full conditional menu tree still requires a dedicated extraction pass.

### `components/footer.js`

- Footer includes navigation, subscribe modal, PWA help, pictures, and intersection-observer behavior.
- Footer contains substantial hardcoded content and links; these need a content inventory separate from WordPress-backed records.

## Observed runtime hooks and transformations

- `use-scroll-to-section.js`: uses location state and URL hash to restore/scroll to sections, with a header offset of 62 px; it also imports detail-opening behavior.
- `use-intersection-observe.js`: uses IntersectionObserver to set visibility state for a referenced element.
- `use-hide-sidebar.js`: uses IntersectionObserver to hide the sidebar while figures are visible.
- `core/status-data.js`, `core/topic-data.js`, `core/term-data.js`, `core/posts-archive-data.js`, and `core/topics-archive-data.js`: derive route-specific metadata, canonical URLs, breadcrumbs, title/description, schema data and image metadata. These transformations must be represented as deterministic presentation rules or generated metadata, not discarded as source-only code.

## Design-system evidence

- `scss/_variables.scss` defines typography sizes, page width (1300 px), timeline width (600 px), and z-index layers.
- `scss/_global.scss` establishes RTL document direction, Vazir font, base sizing, and legacy icon pseudo-element classes.
- The SCSS tree contains Font Awesome 6 variants and a separate `ico` icon stylesheet. Icon coverage requires class-level mapping and asset/font provenance; a list of visible icon names alone is insufficient.

## Coverage and open work

| Area | Status |
|---|---|
| Full src file/path/blob inventory | Complete |
| Broad file classification | Complete |
| Route-generation entrypoint and five generators | Inspected |
| Navigation item behavior | Inspected |
| Layout sticky-scroll behavior | Inspected |
| Footer and top-nav hardcoded content | Partial; full extraction pending |
| All 14 ad component static semantics | Individually classified in `migration/reports/ad-implementation-semantic-inventory.md`; runtime placements/call sites remain pending |
| Full GraphQL field/query catalog | Pending |
| Complete menu tree and conditions | Pending |
| SCSS token extraction and icon class map | Partial |
| Browser/runtime observation | Not performed |

## Migration constraints

- Do not infer the complete menu tree or ad targeting from a single component excerpt.
- Preserve source file/blob provenance for every extracted rule.
- Keep hardcoded presentation content distinct from database-backed content.
- Route generation must be reverse-testable against the pinned Build routes.
- Runtime-only behavior remains an explicit unresolved area until observed or fully established from source code.
