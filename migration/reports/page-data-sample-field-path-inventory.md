# Pinned page-data sample field-path inventory

## Evidence boundary

Inspected four JSON documents directly from `p1458/phdnews` at public Build commit
`31e75b2f20d89b7b19db34a005246ea83cd8fae3` through the GitLab repository-file API:

- `gatsby-site/public/page-data/app-data.json`
- `gatsby-site/public/page-data/shared/1982/page-data.json`
- `gatsby-site/public/page-data/status/017110/page-data.json`
- `gatsby-site/public/page-data/topics/page-data.json`

This is a representative sample, not the full 432-file extraction or a complete schema.
No raw article body, comment text, author names, or other payload values are reproduced here.

## Document envelope

| JSON path | Meaning | Disposition |
|---|---|---|
| `componentChunkName` | Gatsby page template/component identity | direct |
| `path` | Published route | direct |
| `result.data` | GraphQL result payload | retained_raw until all nested mappings are complete |
| `pageContext` | Route-specific context and stable entity IDs | direct |
| `staticQueryHashes[]` | Gatsby static-query build references | retained_raw |
| `app-data.json:webpackCompilationHash` | Build/runtime compilation identifier | retained_raw; not content identity |

## Article template: `shared/1982`

Observed root field paths:

- `result.data.post.pk`, `uri`, `sl`, `title`, `dt`, `ud`, `hm`, `jd`, `rt`, `cc`
- `result.data.post.seo.{title,md,ot,od,oi,tt,td,ti,ca,sc.raw}`
- `result.data.post.bc[]` with `text` and `url`
- `result.data.post.it.{alt,fc,bc}`
- `result.data.post.vs.{s0,s1}`
- `result.data.post.hs.{s0,s1,s2,s3}`
- `result.data.post.ss.{s0,s1,s2,s3}`
- `result.data.post.tags.nodes[]` with `tn,uri,tu,sl`
- `result.data.post.usr.node.fn`
- `result.data.post.usr.node.pf.{pn,hl,ic,ac,ir,sj,sw,sj1,sw1,tw,in}`
- `result.data.allComments.comments[]`
- `result.pageContext.id`

Field dispositions:
- Route, primary post key, slug, title, dates, canonical URI: direct.
- SEO metadata and raw JSON-LD: direct/retained_raw; preserve JSON-LD as structured raw source until schema normalization is verified.
- Breadcrumbs, tags, and image rendition maps: direct nested collections; retain array order and nullable rendition slots.
- User profile subfields: direct but optional/nullable; do not infer missing profile data.
- `allComments.comments`: direct collection; an empty array is meaningful and differs from unavailable/null.
- `pageContext.id`: retained as source identity evidence; decode only under a separately documented rule.

## Discussion/comment template: `status/017110`

Observed root field paths:

- `result.data.status.{pk,content,dt,hm,jd,prk,hasParent,rc,cc,ct}`
- `result.data.status.usr.node.fn`
- `result.data.status.tags.nodes[]`
- `result.data.status.pf.{pn,hl,ic,ac,ir,sj,sw,sj1,sw1,tw,in}`
- `result.data.status.parent.node.{pk,content,dt,hm,jd,prk,hasParent,rc,cc,ct}`
- `result.data.status.parent.node.tags.nodes[]`
- `result.data.status.parent.node.co.node.pk`
- `result.data.status.co.node.{sb.st,seo.*,bc[],rt}`
- `result.data.status.topic.{pk,content,dt,hm,jd,prk,hasParent,rc,cc,ct}`
- `result.data.status.topic.tags.nodes[]`
- `result.data.status.topic.co.node.{pk,sl}`
- `result.data.allComments.comments[]`
- `result.pageContext.{id,permalinkKey,rootKey,postId}`

Relationship evidence:
- Child status `pk=017110` points to parent `pk=47821e` via `parent.node.pk` and `prk`.
- Parent points to containing article/topic `pk=964e` via `parent.node.co.node.pk`.
- `pageContext.rootKey=47821e` agrees with the parent key in this sample.
- The separate `topic.pk=47821e` representation duplicates the parent/root entity view; it must be reconciled by stable key, not title or slug.
- `hasParent`, `prk`, `parent.node`, and `pageContext.rootKey` are redundant relationship evidence. Keep their source provenance and validate consistency before canonicalizing.

## Topics archive template: `topics`

Observed paths:

- `result.data.tp.nodes[]`
- Each node includes `pk,content,dt,hm,jd,prk,hasParent,rc,cc,ct`
- `result.data.tp.nodes[].usr.node.fn`
- `result.data.tp.nodes[].tags.nodes[]`
- `result.data.tp.nodes[].pf.{pn,hl,ic,ac,ir,sj,sw,sj1,sw1,tw,in}`
- `result.data.tp.nodes[].co.node.{pk,sl}`
- `result.pageContext.{offset,topicsPerPage,nextPagePath,previousPagePath,pageNumber,totalPages}`

Disposition:
- Topic list ordering is source ordering and must be preserved.
- Topic-to-channel/container reference is `co.node.pk`; `sl` is descriptive route data, not a relationship key.
- Pagination values and next/previous paths are direct presentation/navigation data.
- Nullable `prk`, profile fields, and empty tag arrays must remain distinguishable.

## Relationship ledger candidates

| Relation | From | To | Evidence | Current status |
|---|---|---|---|---|
| article-tag | post.pk | tag | `post.tags.nodes[]` | observed shape; full IDs require schema/source confirmation |
| comment-parent | status.pk | parent.pk | `status.prk`, `parent.node.pk` | observed and internally consistent in sample |
| comment-root | status.pk | root topic.pk | `pageContext.rootKey`, `topic.pk` | observed and internally consistent in sample |
| topic-container | topic.pk | container.pk | `topic.co.node.pk` | observed shape |
| article-author | post.pk | author | `post.usr.node.fn`, profile fields | display projection only; stable author ID not present in this sample |
| article-route | post.pk | route | `post.uri`, outer `path` | observed route projection |

Do not create canonical foreign keys from a display name, slug, or URL when a stable source key is absent.

## Remaining work

- Inspect all 13 template query documents and expand fragment spreads and aliases into complete nested field paths.
- Compare query field paths with every relevant page-data template family, not only these samples.
- Determine stable IDs for authors, tags, media, and related entities from source queries/schema.
- Run the extractor on all 432 exact source files and reconcile every Git blob SHA with the committed manifest.
- Obtain the WordPress database schema/rows and GraphQL introspection separately; page-data cannot prove database completeness.
- Validate parent/root/container relationships across the complete corpus before generating canonical Markdown.
