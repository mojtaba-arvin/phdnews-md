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
- `all.module.scss` contains 30 media-query blocks and many component-specific responsive overrides; observed width thresholds include 355, 370, 436, 460, 468, 488, 490, 564, 618, 634, 666, 768, 900, 1120, 1160, 1180, 1300, 1500 and 1720 px.
- Responsive behavior is distributed across component styles rather than a single design-token system. Preserve exact selectors and component-level overrides before normalizing tokens.

## Coverage boundaries

Completed here: pinned path/blob inventory for all 160 source files; full snapshots of the listed source subsets; all 14 ad implementation snapshots; all 32 SCSS snapshots; static/public path/blob inventory; confirmed page-generation, form, download, PWA, navigation, SEO, analytics and image-format contracts.

Not completed: semantic review of every one of the 71 general components and 17 hooks; all asset bytes and hashes for remote media; full menu and ad-placement extraction with conditions/order; service-worker internals; provider/API contract validation; final component-to-page call graph; field dispositions; canonical Markdown database generation; renderer and reverse validation.
