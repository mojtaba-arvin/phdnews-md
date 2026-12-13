# Static-query hook consumer inventory

## Evidence pins
- Source repository: `p1458/phdnews`
- Source commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Search scope: pinned Gatsby source tree, `gatsby-site/src/**`.
- The ten active static-query hooks and their GraphQL operations are mapped in `static-query-hash-source-reconciliation.md`.

## Hook-to-consumer mapping

| Hook | Operation | Source consumers |
|---|---|---|
| `useAzadNews` | `AZAD_NEWS` | `templates/index.js` |
| `useFeaturedNews` | `FEATURED_NEWS` | `components/content-footer.js`, `templates/index.js`, `templates/post.js` |
| `useHomeMetadata` | `HOME_METADATA` | `core/topic-data.js`, `core/topics-archive-data.js`, `templates/index.js` |
| `useLatestNews` | `LATEST_NEWS` | `components/post-entry.js` |
| `usePhd1401` | `PHD_1401` | `templates/index.js` |
| `usePhd1402` | `PHD_1402` | `templates/index.js` |
| `usePhdWidthoutExam` | `PHD_WE` | `templates/index.js` |
| `usePhdTestNewsCatMetadata` | `PHDTESTNEWS_CAT_METADATA` | No source consumer found |
| `useSiteMetadata` | `SITE_METADATA` | `components/ad/ad-4.js`, `breadcrumb.js`, `comment-actions.js`, `compose-reply-form.js`, `footer.js`, `header.js`, `layout.js`, `seo.js`, `subscription.js`, `top-nav.js`, `topics-help.js`, `twitter-share.js`, `core/posts-archive-data.js`, `core/status-data.js`, `core/term-data.js`, `core/topic-data.js`, `core/topics-archive-data.js`, `pages/404.js`, `templates/index.js`, `templates/post.js`, `templates/shared.js` |
| `useTopicsMetadata` | `TOPICS_METADATA` | `core/topic-data.js`, `core/topics-archive-data.js`, `templates/topics-archive.js` |

## Findings
- Nine of ten active static-query hooks have at least one source consumer in the pinned source tree.
- `usePhdTestNewsCatMetadata` is defined and its static-query payload exists in the Build, but no source file references its exported symbol or import path. Treat it as an orphaned query/hook candidate, not as safe-to-delete code. Preserve its payload and provenance until the full source inventory and historical behavior review are complete.
- `useSiteMetadata` is a cross-cutting dependency used by presentation, navigation, SEO, interaction, and core data helpers. Its fields must not be collapsed into page-specific content fields.
- `useFeaturedNews` is consumed by both templates and shared components, so its rendering behavior is not limited to the home page.
- The commented-out `FEATURED_TOPICS` query remains inactive and is not included in the ten active hooks.

## Search limits
The consumer list is source-level symbol/import matching at the pinned commit. It does not prove runtime execution, conditional rendering, or which component branches appear on every route. No unused hook or component is removed.