# Source component, asset and runtime behavior inventory

## Evidence pins

- Legacy repository: `p1458/phdnews`
- Source commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Build commit: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Inventory paths and Git blob IDs are recorded in `migration/inventory/source-code/source-file-inventory.json` and `migration/inventory/assets/static-and-build-asset-inventory.json`.

## Exact source-tree inventory

The pinned `gatsby-site/src` tree contains 170 entries: 160 files and 10 directories.

| Source family | Files |
|---|---:|
| General components (excluding ad implementations and style module) | 71 |
| Ad implementations and ad support components | 16 |
| Core data/navigation helpers | 10 |
| Hooks | 17 |
| Pages | 1 |
| Templates | 13 |
| SCSS files | 32 |
| **Total** | **160** |

All 160 paths are represented in the source-file inventory with Git blob IDs and path-derived family classification. This is path/blob coverage, not a claim that every source file has been semantically reviewed.

## Full source snapshots preserved

The following source files are preserved byte-for-byte as UTF-8 content in migration snapshots, each tagged with the pinned source commit:

- Gatsby runtime, config, navigation, footer, widgets: 10 files in `migration/snapshots/source/presentation-runtime-core.json`.
- All 13 route templates: `migration/snapshots/source/templates.json`.
- All 14 ad implementations: `migration/snapshots/source/ad-implementations.json`.
- Comment/reply composition, copy/download, subscription, SEO and post action components: 12 files in `migration/snapshots/source/interaction-components.json`.
- Core helpers, browser hooks and 404 page: 16 files in `migration/snapshots/source/core-hooks-and-error-page.json`.
- Layout, header, picture, post-picture, pagination, list and topic renderers: 10 files in `migration/snapshots/source/rendering-components.json`.
- All five Gatsby page-generation utilities: `migration/snapshots/source/gatsby-page-generation-utils.json`.
- All 31 files under `gatsby-site/src/scss` are preserved across `styles-part-001.json`, `styles-part-002.json`, and `styles-part-003.json`; the remaining `components/style-modules/all.module.scss` is preserved in `migration/reports/style-system-inventory.json`.

## Page-generation and route contract

`gatsby-node.js` delegates page creation to five utilities: posts, tag archives, comments, topics, and category archives.

Observed route families include:

- Article shared landing pages: `/shared/{post.pk}/`.
- Discussion status pages: `/status/{comment.permalinkKey}/`.
- Discussion topic pages: `/topic/{comment.permalinkKey}/` (the utility includes a distinct topic route branch).
- Global topic archive: `/topics/` and paginated `/topics/page/{n}/`.
- Category and hashtag archives, with separate post, topic and reply templates and paginated archive paths.
- Special WordPress post slug `topics` is excluded from ordinary post generation; it remains a discussion-container target.
- Category archive generation excludes slugs including `uncategorized`, `topics`, `news`, `articles`, `sponsored-content`, `phdtest`, and `phdtest-1401`.

Templates: `index.js`, `post.js`, `shared.js`, `status.js`, `topics-archive.js`, plus category and hashtag index/posts/replies/topics templates.

## Confirmed runtime and interaction contracts

| Area | Observed behavior | Evidence / migration implication |
|---|---|---|
| Comment/reply submission | Client form accepts 1–280 characters, posts JSON to configured `commentApi`, with post key (fallback `964e`), text, optional parent key and optional tag. It handles server `hasError`, network failure, sending state and clears the form on success. | Preserve request payload and error/success state; this is a write integration, not static content. |
| Comment API | Gatsby site metadata configures `https://api.phdnews.workers.dev/comments/`. | External runtime contract; API implementation and data persistence are not in the pinned Gatsby source. |
| Email subscription | Modal submits through a Follow.it subscription form URL embedded in source. | Preserve provider/form target and opt-in UX; provider-side subscriber records are not in source/build evidence. |
| Image download | Fetches image as a blob, invokes file save, resets button label; alerts on failure. | Preserve download semantics, filename and failure feedback. |
| PWA | Registers `/sw.js` on route updates, calls service-worker update, marks root element when update is available. | Preserve install/offline/update behavior; service-worker implementation and cache contents require separate inspection. |
| WebP support | Browser startup checks WebP and adds a no-WebP body class; image components expose WebP/JPEG variants. | Preserve format negotiation and fallback, not only the image URL. |
| Navigation | Top navigation and footer contain hard-coded links and conditional interactive behavior; nav items include keyboard/click handlers. | Extract links, ordering, labels, icon classes and conditions into explicit navigation IR; do not infer from rendered links alone. |
| Table of contents | Heading observation and scroll-to-section helpers interact with document/window and anchor navigation. | Preserve heading IDs, offset behavior, scroll behavior and active-section state. |
| SEO | Dedicated SEO component plus GraphQL SEO fields and schema markup are used. | Preserve page-level title/description/canonical/social metadata and structured data separately from visible body content. |
| Advertising | 14 distinct ad components plus ad-container/ad-item support are present. | Treat placements, conditions, creatives, links, media and tracking as separate inventory items; do not collapse into one generic ad record. |
| Analytics | Gatsby config includes Microsoft Clarity and Google Analytics plugins and related CSP/preconnect entries. | These are external integrations; IDs/configuration and consent/privacy behavior need explicit migration decisions. |

## External systems and unavailable source

- WordPress GraphQL is configured from `WPGRAPHQL_URL`, with default `http://192.168.1.3:8080/graphql`. The pinned source does not prove that the private endpoint is currently reachable.
- Comment writes use the Cloudflare Worker endpoint above.
- Email subscription uses Follow.it.
- Analytics includes Microsoft Clarity and Google Analytics.
- Assets and media reference `phdnews.github.io`, Instagram, LinkedIn and Twitter/X.
- Database dump/schema and a reachable GraphQL endpoint remain unavailable; no database row, stable author ID, or true FK can be asserted from this source inventory.

## Static and public-build asset inventory

- `gatsby-site/static`: 18 files.
- `gatsby-site/public`: 1,892 files.
- Combined inventory: 1,910 entries with path and Git blob ID.
- The combined extension counts include generated page-data JSON, HTML, XML/RSS/sitemap, JS bundles, CSS, source maps and a small set of local image/icon assets. These must not be treated as 1,910 media assets.
- Several prominent images, logos, ad creatives and a video are remote URLs embedded in components/configuration. 65 source URL references have been extracted into `migration/inventory/assets/remote-url-reference-inventory.csv` and classified as media, API, social, analytics or other external links. Remote bytes have not yet been downloaded or content-hashed.
- Full taxonomy page-data payload bytes are not yet materialized in the destination; the 298 path batches are retained as extraction/reconciliation evidence.

## Style-system evidence

- `_variables.scss` defines a font-size scale, page/timeline max-widths, background/border colors and a set of z-index contracts.
- Global typography includes Vazir with Arial fallback.
- A source-level audit distinguishes actual media queries from width utility declarations in `all.module.scss`: 30 media blocks comprise 25 active and five commented-out blocks. The active blocks contain 17 unique width breakpoints: 315, 355, 370, 436, 460, 468, 490, 564, 666, 768, 900, 1120, 1180, 1300, 1500, 1720 and 2100 px. Three additional widths (320, 618 and 1160 px) occur only in commented-out media rules. The two Sass values `$page-container-max-width: 1300px` and `$timeline-container-max-width: 600px` are sizing tokens, not media breakpoints. Values such as 488px and 634px are component utility widths, not media-query thresholds. Two retina media rules and one standalone-display media rule have no width breakpoint.
- Responsive behavior is distributed across component styles rather than a single design-token system. Preserve exact selectors and component-level overrides before normalizing tokens.

## Coverage boundaries

Completed here: pinned path/blob inventory for all 160 source files; full snapshots of the listed source subsets; all 14 ad implementation snapshots; all 32 SCSS snapshots; static/public path/blob inventory; confirmed page-generation, form, download, PWA, navigation, SEO, analytics and image-format contracts.

Not completed: semantic review of every one of the 71 general components and 17 hooks; all asset bytes and hashes for remote media; full menu and ad-placement extraction with conditions/order; service-worker internals; provider/API contract validation; final component-to-page call graph; field dispositions; canonical Markdown database generation; renderer and reverse validation.


## Follow-up: structured navigation, ad call sites and PWA runtime

### Navigation

The active `NavItem` configuration has been extracted from `top-nav.js` and `footer.js` into `migration/inventory/runtime-behaviors/navigation-item-inventory.csv`:
- 24 active call sites: 6 in top navigation and 18 in footer content.
- Each row preserves source order/line, item title, item path, anchor target ID, hover title, icon class and styling context.
- A separate link-call-site CSV records 14 literal/dynamic HTML or Gatsby link instances.
- These are not all equivalent to a global menu: footer entries include contextual inline editorial links and details sections. Preserve placement/context rather than flattening every link into one navigation list.

### Advertising

- 29 active `Ad1`–`Ad14` component call sites were extracted across homepage, article, category and topic archive components.
- 13 of the 14 ad implementations have active call sites in the reviewed templates/components.
- `Ad13` is preserved as source but its import and JSX usage are commented out in the homepage template; it must not be silently treated as a live placement.
- The call-site ledger records component, file, line, nearest ad-container title and local conditional context. It remains necessary to map all creative-level links/media/tracking and confirm any runtime condition in every call site.

### Generated PWA service worker

The exact Build artifact `gatsby-site/public/sw.js` is preserved in `migration/snapshots/build/pwa-runtime-artifacts.json`. It confirms:
- Workbox 4.3.1; `skipWaiting` and `clientsClaim`.
- Initial precache entries include the webpack/runtime/framework/style/app bundles, offline app-shell fallback and manifest; generated precache manifest is concatenated.
- Cache-first strategy for JS, CSS and static resources.
- Stale-while-revalidate for Gatsby page-data JSON, image/font/JS/JSON/CSS extensions and Google Fonts CSS.
- IndexedDB-backed per-path resource lists; navigation uses the offline app shell only when the app bundle and all path resources are cached, otherwise it falls back to network.
- Message API supports setting/clearing path resources and enabling/disabling the offline shell.
- The browser entrypoint registers `/sw.js` and requests an update on route changes.

The PWA manifest, robots.txt, font CSS and Android asset-links file are preserved alongside the service worker. This is generated Build evidence, not proof of current production cache state.
- The eight manifest PNGs are now materialized under `runtime/pwa/ico/`; their Git blob IDs and square pixel dimensions are verified against the pinned source asset inventory. Deployment must publish them at the origin-root `/ico/` paths.


### Icon font and component dependency graph

- The custom `ico` font stylesheet maps 154 icon classes to code points. `migration/inventory/assets/icon-font-glyph-map.csv` records the class, code point, glyph preview and occurrence count in the preserved source snapshots.
- 68 distinct custom icon classes are used in the reviewed source snapshots; all 68 resolve to a declared code point. The font binary is externally hosted at the pinned URL in the remote URL inventory, so semantic icon names/visual artwork are not yet proven from the font file itself.
- The component dependency graph covers 87 component JavaScript files, 272 local component import edges and 131 external imports.
- The combined template/component graph adds 13 template nodes and 97 template import edges. Four legacy imports to per-component SCSS modules are commented out; active imports resolve to the shared `all.module.scss`. There are zero unresolved active local imports in this graph.
- These are static import edges, not a complete runtime render/call graph; conditional rendering and dynamic component selection still require separate reconciliation.
