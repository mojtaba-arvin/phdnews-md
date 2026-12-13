# Gatsby template GraphQL selection inventory

## Scope and provenance

- Legacy project: GitLab project `p1458/phdnews` (project ID `32649120`)
- Immutable source commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Source root: `gatsby-site/src/templates/`
- Extraction: raw template source retrieved at the pinned commit; GraphQL template literals enumerated independently from React component code.
- This is a static source inventory. It is not server-side schema introspection and does not prove that the private WordPress GraphQL endpoint was reachable.

## Template query registry

| Template | Operation | Root response aliases | Fragment spreads |
|---|---|---|---|
| `cat-index.js` | `GET_CAT_INDEX` | `cat, tp, rp, pq` | `termSeoFields, CommentFields, PostSummaryFields` |
| `cat-posts.js` | `GET_CAT_POSTS` | `cat, pq` | `termSeoFields, PostSummaryFields` |
| `cat-replies.js` | `GET_CAT_REPLIES` | `cat, rp` | `termSeoFields, CommentFields, PostSummaryFields` |
| `cat-topics.js` | `GET_CAT_TOPICS` | `cat, tp` | `termSeoFields, CommentFields` |
| `index.js` | `GET_POSTS` | `tp, pq` | `CommentFields, PostSummaryFields` |
| `post.js` | `GET_POST` | `post` | `postSeoFields, PostSummaryFields, CommentFields` |
| `shared.js` | `GET_SHARED` | `post` | `postSeoFields, PostSummaryFields, CommentFields` |
| `status.js` | `GET_STATUS` | `status` | `CommentFields, postSeoFields, PostSummaryFields` |
| `tag-index.js` | `GET_TAG_INDEX` | `tag, tp, rp, pq` | `termSeoFields, CommentFields, PostSummaryFields` |
| `tag-posts.js` | `GET_TAG_POSTS` | `tag, pq` | `termSeoFields, PostSummaryFields` |
| `tag-replies.js` | `GET_TAG_REPLIES` | `tag, rp` | `termSeoFields, CommentFields, PostSummaryFields` |
| `tag-topics.js` | `GET_TAG_TOPICS` | `tag, tp` | `termSeoFields, CommentFields` |
| `topics-archive.js` | `GET_TOPICS_PAGE` | `tp` | `CommentFields` |

Observed totals: 13/13 template files contain one GraphQL template literal and one named operation (13 operations total). Four distinct fragment names occur at six definition sites: `termSeoFields` is defined in both category/tag index templates, and `postSeoFields` is defined in both `index.js` and `shared.js`; `PostSummaryFields` and `CommentFields` each have one definition site. The extracted query-literal text totals 20,351 characters. These counts are limited to the 13 template files and this pinned revision. The two declaration sites for each repeated name have matching type conditions and identical selection bodies after whitespace normalization (366 normalized characters for `termSeoFields`; 407 for `postSeoFields`). They remain separate source evidence. A parser/compiler-level check is still required to establish whether the pinned Gatsby toolchain scopes or deduplicates these identical declarations.

## Fragment definition registry

| Fragment | Type condition | Definition file | Git blob SHA |
|---|---|---|---|
| `termSeoFields` | `WpTaxonomySEO` | `gatsby-site/src/templates/cat-index.js`, `gatsby-site/src/templates/tag-index.js` | `a12e4524545a12599dc0ea288a7e77d80e02fff9`, `3e0f9f1ed5526379673478edf5d043cc2ed5b090` |
| `PostSummaryFields` | `WpPost` | `gatsby-site/src/templates/index.js` | `0f46c3fe483d8bced998aecbe22f1b09f34fb782` |
| `CommentFields` | `WpComment` | `gatsby-site/src/templates/index.js` | `0f46c3fe483d8bced998aecbe22f1b09f34fb782` |
| `postSeoFields` | `WpPostTypeSEO` | `gatsby-site/src/templates/index.js`, `gatsby-site/src/templates/shared.js` | `0f46c3fe483d8bced998aecbe22f1b09f34fb782`, `65aba473b56f4391a89e0fc7e799e3f6c69eda65` |

The fragment names above are statically defined in the pinned template sources. `termSeoFields` and `postSeoFields` each have two declaration sites. The duplicate declaration pairs have identical normalized bodies and matching type conditions, but their compiler behavior remains to be verified against the pinned Gatsby build environment; do not silently collapse the source declaration sites.

### Nested field selections captured by the fragment definitions

- `PostSummaryFields on WpPost`
  - Scalar/aliased fields: `commentCount(cc)`, `uri`, `slug(sl)`, `permalinkKey(pk)`, `date(dt: yyyy-MM-ddTHH:mm:ssZ)`, `date(ud: yyyy-MM-DD)`, `date(hm: HH:mm)`, `jalaliDate(jd)`, `title`.
  - `quote(text)`.
  - `imgText(alt, figcaption(fc), backgroundColor(bc))`.
  - `verticalSources(src500x889Jpg(s0), src500x889Webp(s1))`.
  - `horizontalSources(src640x360Jpg(s0), src640x360Webp(s1), src1280x720Jpg(s2), src1280x720Webp(s3))`.
  - `squareSources(src640x640Jpg(s0), src640x640Webp(s1), src1280x1280Jpg(s2), src1280x1280Webp(s3))`.
  - `tags.nodes(name(tn), uri, totalUsed(tu), slug(sl))`.
  - `author.node(name(fn), profile(profileName(pn), headline(hl), iconClass(ic), avatarClass(ac), isRoyal(ir), src48x48Jpg(sj), src48x48Webp(sw), src320x320Jpg(sj1), src320x320Webp(sw1), twitter(tw), instagram(in)))`.
- `CommentFields on WpComment`
  - Scalar/aliased fields: `permalinkKey(pk)`, `content`, `date(dt: yyyy-MM-ddTHH:mm:ssZ)`, `date(hm: HH:mm)`, `jalaliDate(jd)`, `parentPermalinkKey(prk)`, `hasParent`, `repliesCount(rc)`, `commentCount(cc)`, `commentType(ct)`.
  - `author.node.name(fn)`.
  - `hashtags.hashtag.nodes(name(tn), uri, totalUsed(tu))`, exposed through response aliases `tags.nodes`.
  - `profile(profileName(pn), headline(hl), iconClass(ic), avatarClass(ac), isRoyal(ir), src48x48Jpg(sj), src48x48Webp(sw), src320x320Jpg(sj1), src320x320Webp(sw1), twitter(tw), instagram(in))`.
- `termSeoFields on WpTaxonomySEO` and `postSeoFields on WpPostTypeSEO` both select SEO title/description, OpenGraph and Twitter title/description/images, canonical URL, raw schema, and breadcrumbs. Their exact response aliases differ only where the source text declares them; the full raw selections remain in the pinned source files. `postSeoFields` additionally selects `readingTime(rt)`.

## Interpretation rules

1. Preserve response aliases and underlying GraphQL field names separately. An alias is a response key, not a new source field.
2. Keep the three formatted `date` selections distinct by alias and format argument; do not collapse them into one value.
3. Treat filter, sort, limit, skip, and variable arguments as query execution metadata, not selected response fields.
4. Inline type conditions (for example `... on WpPost`) are conditional selection branches and must remain explicit in a fully expanded IR.
5. A field absent from one of the four sampled Build JSON documents is `not_observed_in_sample`, not evidence that the source query cannot return it.
6. Commented-out GraphQL selections are not active selections; retain them only in a separate source-comment inventory if needed.

## Source blob manifest

| Template | Git blob SHA |
|---|---|
| `cat-index.js` | `a12e4524545a12599dc0ea288a7e77d80e02fff9` |
| `cat-posts.js` | `ff737d8f46f732f5aa9df5bfbd013dfc425451bd` |
| `cat-replies.js` | `e86caa586c8585a3a6e5da9e7ec29dac13726cd4` |
| `cat-topics.js` | `74aaf3c335addff9e6a8246e958c558c7acb8682` |
| `index.js` | `0f46c3fe483d8bced998aecbe22f1b09f34fb782` |
| `post.js` | `ab1300b29d18aad50b5b2366232a15f48bfb3be7` |
| `shared.js` | `65aba473b56f4391a89e0fc7e799e3f6c69eda65` |
| `status.js` | `68a236a3c272c04597ed83e047f0b1415dae0b16` |
| `tag-index.js` | `3e0f9f1ed5526379673478edf5d043cc2ed5b090` |
| `tag-posts.js` | `d574de92e2047fe812bece27920c40c5e8d77ea8` |
| `tag-replies.js` | `bfc1be1ceb43bb6f6c20415b3c2d887c98da3d29` |
| `tag-topics.js` | `a6d8eb2efbd54bcf862055367f84b47c1f677725` |
| `topics-archive.js` | `7f5016b6072130244d9cc57d12939e9c7cadc54f` |

## Outstanding validation

- Implement a GraphQL-aware parser/visitor to emit a machine-readable nested selection IR, including aliases, arguments, directives, inline fragments, and fragment spreads.
- Resolve and validate the fragment closure against every operation, including duplicate/overlapping field selections.
- Compare complete expanded response paths against all 432 pinned Build page-data JSON documents, not only the four representative samples.
- Introspect the actual WordPress GraphQL schema and database separately when an authorized export/endpoint is available.
- Validate query result nullability and runtime behavior; static query text cannot establish them.

GitHub Actions are disabled by the repository owner because this is a private repository on the Free plan. No CI result is claimed; local deterministic tests remain the applicable validation path.
