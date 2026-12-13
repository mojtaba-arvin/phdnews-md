# Static-query hash to source-hook reconciliation

## Pinned evidence
- Gatsby source: `p1458/phdnews` at `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Public Build: `p1458/phdnews` at `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- Page-data manifest: 432/432 exact paths and Git blob SHAs reconciled.
- Static-query payloads: all 10 files under `gatsby-site/public/page-data/sq/d/*.json` were retrieved and parsed.

## Active static queries

| Query hash | Operation | Source hook | Root response field | Structural path patterns |
|---|---|---|---|---:|
| `2032640373` | `FEATURED_NEWS` | `src/hooks/use-featured-news.js` | `allFeaturedNews` | 57 |
| `2439822674` | `PHDTESTNEWS_CAT_METADATA` | `src/hooks/use-phdtestnews-cat.js` | `cat` | 23 |
| `2539904899` | `AZAD_NEWS` | `src/hooks/use-azad-news.js` | `allAzadNews` | 57 |
| `2624866240` | `TOPICS_METADATA` | `src/hooks/use-topics-metadata.js` | `topics` | 27 |
| `2688450496` | `LATEST_NEWS` | `src/hooks/use-latest-news.js` | `allLatestNews` | 57 |
| `2976903261` | `HOME_METADATA` | `src/hooks/use-home-metadata.js` | `home` | 13 |
| `3015865760` | `PHD_1401` | `src/hooks/use-phd-1401.js` | `allPhd1401` | 57 |
| `3098110893` | `PHD_1402` | `src/hooks/use-phd-1402.js` | `allPhd1402` | 57 |
| `575076546` | `SITE_METADATA` | `src/hooks/use-site-metadata.js` | `site` | 21 |
| `913765824` | `PHD_WE` | `src/hooks/use-phd-without-exam.js` | `allPWE` | 57 |

The source operation names and root response fields were read from the pinned hook GraphQL documents. The Build hash mapping was confirmed by matching each JSON payload's root field to the corresponding source query root. All ten payloads parsed as JSON.

## Inactive and non-query references
- `src/hooks/use-featured-topics.js` contains a commented-out `FEATURED_TOPICS` query; it is not counted as an active static query and has no corresponding payload in the ten-file inventory.
- `src/components/custom-widget.js` and `src/components/topic-widget.js` contain explanatory references to `useStaticQuery` in comments, not active calls.
- Ten static-query payloads are distinct from the 13 page-template GraphQL operations and must be included in the migration IR separately.

## Path-count method and limits
Structural path patterns count object/container and leaf paths while representing arrays with `[]` and inspecting the first element only. Counts are not record counts and do not prove every array element has identical shape. This inventory maps query hashes to source hooks and payloads; it does not yet assign canonical field dispositions or reconcile every payload field against database columns.

## Next mapping work
- Expand each active static query into nested response paths using the same alias-aware parser.
- Map each hook to its component call sites and page families.
- Reconcile static-query fields against the page-template GraphQL inventory without collapsing fields that have different source provenance.
- Keep commented-out query definitions and hardcoded widget content in the source inventory with explicit inactive/static dispositions.