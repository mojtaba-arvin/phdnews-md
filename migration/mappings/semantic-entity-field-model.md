# Semantic entity and field-family mapping (source-evidence stage)

## Evidence boundary

- Legacy Gatsby/WordPress source: `p1458/phdnews` at `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Public Build: `p1458/phdnews` at `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- Evidence inspected: all 13 template GraphQL operations and four fragment definitions, ten active static-query documents/payloads, template/core/component source, and the 1,719-row provenance ledger.
- This is a semantic source mapping, not a claim that the old WordPress database schema or row-level data have been extracted. The remote database and live GraphQL schema remain unavailable.

## Entity candidates

| Source type / response family | Candidate canonical entity | Confidence | Mapping rule |
|---|---|---|---|
| `WpPost` / `post`, `co.node` | `article` | high | Preserve WordPress post identity, permalink key, slug, URI, title, content, dates, author, media, SEO, FAQ, video, subscription and taxonomy references. |
| `WpComment` / `status`, `topic`, `tp.nodes`, `rp.nodes` | `discussion_entry` | high | One source entity family represents both topic roots and replies. Preserve `commentType`, `hasParent`, `parentPermalinkKey`, `permalinkKey`, and `commentedOn`; do not split into separate tables based only on route names. |
| `WpCategory` / `cat` | `category` | high | Keep category identity and taxonomy counts separate from hashtag/tag identity. |
| `WpTag` / `tag` | `hashtag` | high | Keep tag identity and its taxonomy relationships distinct from categories. |
| `WpUser` / `usr.node` | `author` | high | Preserve source user identity and profile fields; do not infer a person record from display name alone. |
| `site`, `home`, `topics` static-query roots | `site_configuration` / `presentation_configuration` | medium | These are global/configuration projections, not article or discussion records. Preserve each hook/query provenance. |
| `seo`, `subscription`, `profile`, `faqBlock`, media source objects | owned value objects / relations | medium-high | Keep nested source boundaries and ownership; normalize only after database evidence is available. |

## Relationship candidates

| Source relation | Canonical edge candidate | Required preservation |
|---|---|---|
| `WpComment.parent` / `parentPermalinkKey` | `discussion_entry.parent` | Parent identity, root identity, nullability and source ordering. |
| `WpComment.commentedOn` | `discussion_entry.article` | Referenced post identity and source type. |
| `WpPost.author` / `WpComment.author` | `article.author` / `discussion_entry.author` | WordPress user identity; retain nullable/missing author cases. |
| `WpPost.categories`, `WpPost.tags`; comment `hashtags` | taxonomy membership edges | Preserve relation kind, source ordering, and category-vs-hashtag distinction. |
| `WpComment.replies` | reverse child relation | Preserve order and distinguish absent, empty, null, and unqueried. |
| `WpPost` media source groups | article media references | Preserve rendition role, dimensions/format encoded by source field, and alt/caption provenance. |

The source code uses `permalinkKey` as a stable cross-document key in several joins (for example status `parentPermalinkKey` and template `pageContext.rootKey`). This is strong evidence for a source-level relation key, but it does not prove that the database's primary key equals the permalink key. Keep the actual WordPress/Gatsby ID and permalink key as separate identity attributes until DB evidence resolves them.

## Field-family rules

| Source field family | Candidate treatment | Reason / constraint |
|---|---|---|
| `id`, `databaseId`, `permalinkKey` | direct identity fields, distinct keys | Never collapse different identifiers. |
| `slug`, `uri`, `name`, `title`, `content`, `description` | direct source fields | Preserve original values and exact source entity ownership. |
| aliases such as `pk`, `sl`, `tn`, `dt`, `jd`, `prk`, `usr`, `co`, `seo` | query projection aliases | Alias is not a new domain field. Store both response path and original source field path. |
| two aliases of `date` such as `dt` and `hm` | duplicate source projection; semantic distinction unresolved | Both originate from `date`; do not assign separate meanings from alias names alone. |
| `jalaliDate` | direct source-provided calendar representation | Preserve alongside raw date; do not recompute without timezone/calendar rules. |
| `seo.schema.raw` | retained raw structured value | Keep raw JSON/string representation and parse status; generated schema is also modified at render time. |
| `seo.breadcrumbs` | structured source data plus render-time transformations | Preserve source list and record derived page-specific breadcrumb mutations separately. |
| `faqBlock` | structured nested content | Preserve question, answer HTML, group order, and `addToBody`; render code may derive JSON-LD. |
| `horizontalSources`, `verticalSources`, `squareSources` | media rendition collection | Preserve rendition identity, source URL, format, dimensions/role, alt text and caption. |
| `profile` | author/profile value object | Preserve original fields; avatar classes and profile labels are not interchangeable with media URLs. |
| `subscription` | subscription configuration/value object | Preserve title and owning entity; do not flatten into article title. |
| counts such as `count`, `topicCount`, `replyCount`, `totalUsed` | source-provided aggregates | Preserve separately; do not recompute until query filters and aggregation rules are known. |

## Render-time derived values (not source columns)

The Gatsby core modules prove that several values are synthesized or mutated during rendering:

- Archive pagination changes title/description, canonical URL, breadcrumbs, and JSON-LD breadcrumb items.
- Status pages derive a title and description from comment content, use the parent post's media/SEO context, and synthesize RSS feed links.
- Topic/status pages choose different descriptions and breadcrumb structures depending on `hasParent`, and use global topic/home metadata as schema bases.
- Post pages augment the source SEO schema with NewsArticle, organization, image, FAQ and optional video nodes.
- Topic archive pages synthesize local state for newly submitted topics; this UI state is not evidence of a persisted source record.

These must be represented as `derived` or `transformed` in the eventual field ledger, with the producing module and rule recorded. Do not write render-time output back as if it were an original database value.

## Alias and identity invariants

1. Response aliases are transport projections only. Preserve the original GraphQL source field and the alias separately.
2. Same source field selected under multiple aliases remains one source field with multiple projections.
3. Similar aliases in different parent objects are different field paths and must not be globally merged.
4. `slug`, `uri`, WordPress `id`/database ID, and `permalinkKey` remain distinct until reconciled against DB constraints.
5. Topic root and reply are roles of the same `WpComment` source family; retain role-defining fields and parent links.
6. Category and hashtag remain distinct taxonomy types.
7. Query omission, null, empty array, and missing Build field remain distinct evidence states.

## Disposition status

No bulk `direct`, `transformed`, `derived`, `retained_raw`, `excluded`, or `unavailable` dispositions are assigned by this report. It defines candidate entities, field families and invariants from source evidence. Each individual field still needs a ledger row with exact source path, owning entity, transformation, provenance and validation evidence. DB-dependent identity, nullability, defaults, constraints and record counts remain unresolved.

## Next steps

1. Trace every GraphQL ledger path to its consuming template/component and assign an entity candidate without losing source path.
2. Add explicit disposition only where source evidence proves it; retain ambiguous and DB-dependent cases as unresolved.
3. Inspect all 432 page-data documents and all array element shapes before asserting structural invariants.
4. Obtain a pinned DB snapshot/schema and reconcile identifiers, nullability, defaults, counts and foreign keys.
5. Generate the IR and relationship ledger only after the above mappings are traceable and deterministic.

## Build-confirmed special post role

The article/discussion Build relationship slice identified a WordPress post with `permalinkKey=964e` and `slug=topics`. All 45 discussion entries reference it through `commentedOn`. The pinned `create-posts.js` generation query excludes the `topics` slug from ordinary individual post routes. Preserve this source object as `WpPost` with `post_role=discussion_container`; it is not an ordinary article route, but it is a required target for discussion relationships. Do not drop the post merely because no ordinary `post.js` route exists.

The Build snapshot does not expose a stable author database ID in the selected projections. Author display names/profile fields remain values, not join keys. Likewise, tag relationships are currently observed through URI locators, not verified WordPress taxonomy IDs.


## Build-confirmed taxonomy projection

The 298 category/hashtag route payloads yield 13 category terms and 255 hashtag terms. Their GraphQL term projections expose `slug`, `uri`, `name`, `description`, `count`, `topicCount`, `replyCount`, and `totalUsed` through aliases `sl`, `uri`, `tn`, `des`, `pc`, `tc`, `rc`, and `tu`. These alias-to-source-field mappings are verified in the expanded field ledger. Full raw term projections also contain SEO, FAQ, subscription, and presentation settings and are retained.

The public Build exposes no stable database identifier on the category/tag root objects. The current Build evidence index therefore uses `(term_type, uri)` as a locator while retaining slug and all raw fields; it does not assert URI as a WordPress primary key. Across all pagination views, overlapping non-null term fields were consistent for all 268 unique terms.

The 298 taxonomy route payloads yield 298 term-to-article edges, 149 term-to-topic edges, 9 term-to-reply edges, and 235 article-to-hashtag edges. The 235 article-to-hashtag edges match the independent article/shared route projection. These are Build-projection memberships, not database FK verification. Source-provided count aliases remain preserved and are not recomputed from page membership arrays.


## Article date projection aliases verified from the pinned GraphQL source

The three date aliases are separate formatted projections of the same `WpPost.date` source field, not interchangeable duplicate values:
- `dt: date(formatString: "yyyy-MM-ddTHH:mm:ssZ")` — ISO-like timestamp projection.
- `ud: date(formatString: "yyyy-MM-DD")` — date-only projection using the exact source format string.
- `hm: date(formatString: "HH:mm")` — time-only projection.
- `jd: jalaliDate` — separate Jalali date source field.

The full article Markdown drafts retain all three date projections independently. Do not collapse them into one date value or infer timezone conversion from the rendered strings.

## Provisional article Markdown drafts

All 33 full article Build records now have one provisional Markdown draft under `migration/intermediate/markdown-drafts/articles/{permalinkKey}.md`. The HTML body is preserved as the Markdown document body; all other selected GraphQL fields are preserved in a JSON block in the frontmatter. These are intermediate Build snapshots, not the final canonical Markdown schema.

The deterministic renderer is `tools/migration/render_build_article_markdown.py`; it supports write and `--check` modes, rejects duplicate/unsafe permalink keys, and uses atomic file replacement. Its five local unit tests passed.


## Taxonomy field dispositions and render-time mapping

The taxonomy field map at `migration/mappings/taxonomy-build-field-map.csv` assigns source-evidence dispositions to 395 taxonomy-related GraphQL ledger occurrences: 280 direct, 79 retained_raw and 36 unavailable; no taxonomy-related row remains unmapped. This is a scoped result only; the remaining non-taxonomy rows in the 1,719-row ledger are still unresolved.

The 268 Build taxonomy records (13 categories, 255 hashtags) expose 12 top-level fields on every entity. `uri` is a Build locator, not a proven WordPress database key; `slug` remains distinct. Source aggregates `count`, `topicCount`, `replyCount` and `totalUsed` are preserved as supplied. Null descriptions/counts and empty SEO strings are distinct states and must not be coerced.

The 46 terms with FAQ groups expose 92 ordered items. Each item's question and answer HTML is non-null; `addToBody` is null on all 92. FAQPage JSON-LD is a derived page-one projection, not a replacement for the source FAQ content. SEO schema raw JSON parses for all 268 terms, and the 536 source breadcrumb items are preserved separately from pagination-specific breadcrumb/JSON-LD mutations. The OG and Twitter image parent objects are null for all 268 term records; their selected child fields are therefore unavailable in this pinned Build.

Thirteen explicit render rules are recorded in `migration/mappings/taxonomy-render-derived-field-map.csv`. They separate source fields from page-specific title/description/canonical URL, breadcrumbs, JSON-LD, RSS links, pagination totals, tab visibility and term-entry links. Database IDs, taxonomy FK relationships, nullability/default constraints and the exact semantics of `totalUsed` remain unresolved until a pinned WordPress database/schema is available.


## Article and discussion field dispositions

The article/discussion source slice adds 637 mapped GraphQL occurrences: 162 article projections and 475 discussion-entry projections. Combined with the taxonomy slice, 1,032 of the 1,719 enriched ledger rows now have evidence-backed dispositions; 687 remain unresolved. The new article/discussion map contains 538 direct and 99 retained_raw dispositions, with zero unmapped rows in these two candidate groups.

Article, discussion entry, discussion profile, relationship projection and hashtag reference are separate canonical entities/value objects. Author projections remain raw until stable author identity is proven; display names are not join keys. Discussion profile fields are not WordPress author identity. `permalinkKey`, parent and commented-on locators are Build-visible identifiers only, not verified database IDs or foreign keys. Date aliases `dt`, `ud` and `hm` remain distinct formatted projections.

Fifteen render rules are recorded in `migration/mappings/article-discussion-render-derived-field-map.csv`. Article schema/image/FAQ/video/canonical/feed values, status SEO/breadcrumb/schema/feed values and topic root/reply route projections are generated separately from source fields. The pinned `components/comment.js` file is entirely line-commented and is not treated as active rendering code.


## Author and relationship field dispositions

All 204 author-candidate and 147 relationship-candidate ledger occurrences are now assigned dispositions. The author GraphQL projections expose `WpUser.node.name` plus profile fields but no stable `id`/`databaseId`; display names are presentation values only and must never be used for joins. Author profile is preserved as a distinct value object. The relationship slice contains 111 commented-on article target projection fields, 24 parent discussion target projection fields and 12 root wrappers; all target projections remain distinct from their source discussion entries.

The existing Build relationship ledger contains 467 unique edges (45 commented_on, 14 parent, 45 thread_root, 363 tag_reference). All 45 commented-on edges point to the special `topics` post locator `964e`; all 14 parent targets resolve to one of the 31 Build root-topic locators. This is not database FK validation. Combined with taxonomy/article/discussion mapping, 1,383 of 1,719 GraphQL field occurrences have dispositions; 336 remain unresolved.


## Media rendition field dispositions

All 122 media-rendition GraphQL field occurrences across 42 unique source paths are mapped: 24 vertical, 50 horizontal and 48 square; 61 JPEG and 61 WebP. The source dimensions are vertical 500×889, horizontal 640×360/1280×720 and square 640×640/1280×1280. Consumer rules are captured in `migration/mappings/media-rendition-render-contract.csv`: 640×360 is the primary horizontal card image, 640×640 is a narrow-screen source, 500×889 is used for vertical article/sidebar cards, and 1280 variants are open-image link targets with lower-resolution fallbacks. Both WebP and JPEG URLs must be retained.

The 122 mapped fields are structural URL projections, not extracted per-record URL values or copied binaries. The 30 copied files in the remote creative asset snapshot are ad/brand creatives and do not prove content rendition migration. Actual content media URL extraction, source byte/hash reconciliation and local path mapping remain open. The pinned `Picture` component's WebP source is marked `image/jpeg`; this source defect is recorded rather than silently altered.
