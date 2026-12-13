# GraphQL template route-generation reconciliation

## Pinned evidence
- Gatsby source repository: `p1458/phdnews`
- Source commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Public Build commit: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Build page-data manifest: 432 exact path and Git blob SHA matches.

## Why three GraphQL operations have no matching Build route
The operations `GET_CAT_REPLIES`, `GET_TAG_REPLIES`, and `GET_TAG_TOPICS` are used by pagination templates, not by first-page archive routes.

### Category archive
In `gatsby-site/utils/create-cats-archive.js`:
- Lines 121–135 read `cat.topicNodes.nodes`, chunk them, and create `cat-topics.js` pages only when `pageNumber !== 1`.
- Lines 153–166 read `cat.replyNodes.nodes`, chunk them, and create `cat-replies.js` pages only when `pageNumber !== 1`.

### Tag archive
In `gatsby-site/utils/create-tags-archive.js`:
- Lines 175–189 read `tag.topicNodes.nodes`, chunk them, and create `tag-topics.js` pages only when `pageNumber !== 1`.
- Lines 209–223 read `tag.replyNodes.nodes`, chunk them, and create `tag-replies.js` pages only when `pageNumber !== 1`.

### First-page handling
The first page for every used category/tag is created with `cat-index.js` / `tag-index.js` before the paginated topic/reply loops. Those index templates include the first-page `tp` and `rp` data. Therefore the absence of `*/replies/page/*` and `hashtags/*/topics/page/*` in the pinned Build does **not** mean replies/topics were omitted from the site. It means no second-or-later archive page for those combinations is evidenced in this Build.

### Individual status routes
`gatsby-site/utils/create-comments.js` lines 89–90 create each comment's `/status/{permalinkKey}/` route with `status.js`. The top-level `gatsby-site/gatsby-node.js` invokes this generator (line 21). This is a separate route family from category/tag reply pagination.

## Consequence for migration mapping
- `GET_CAT_REPLIES`: pagination-only template; preserve its response contract and route behavior as a conditional page family. The first reply page is represented by `GET_CAT_INDEX`'s `rp` response.
- `GET_TAG_REPLIES`: pagination-only template; first reply page is represented by `GET_TAG_INDEX`'s `rp` response.
- `GET_TAG_TOPICS`: pagination-only template; first topic page is represented by `GET_TAG_INDEX`'s `tp` response.
- `GET_CAT_TOPICS`: the pinned Build does contain category topic pagination routes and a representative document was matched to the operation.

These are route-generation semantics, not proof of actual row counts or threshold values. The configured `repliesPerPage` and `topicsPerPage`, and source query result counts, still require separate evidence before deciding whether a page family should be emitted by the Markdown renderer.

## Boundaries
This report does not infer that a missing pagination route means zero replies/topics, nor that the relevant templates are dead code. It does not replace database extraction or live GraphQL schema validation.