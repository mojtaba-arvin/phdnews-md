# Pinned Gatsby template GraphQL operation and fragment inventory

## Source and method

- Repository: `p1458/phdnews`, GitLab project ID `32649120`.
- Exact source commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Scope: all 13 files under `gatsby-site/src/templates/*.js` identified in the pinned source tree.
- Each file's first Gatsby `graphql` tagged template was inspected. Operation names, variable declarations, fragment definitions, and fragment spread names were inventoried lexically. This is a discovery inventory, not a complete GraphQL AST expansion or schema validation.

## Operations

- `GET_CAT_INDEX` — `gatsby-site/src/templates/cat-index.js`; variables: uri: String!, offset: Int!, postsPerPage: Int!, topicsPerPage: Int!, repliesPerPage: Int!; fragment spreads: `termSeoFields`, `CommentFields`, `PostSummaryFields`.
- `GET_CAT_POSTS` — `gatsby-site/src/templates/cat-posts.js`; variables: uri: String!, offset: Int!, postsPerPage: Int!; fragment spreads: `termSeoFields`, `PostSummaryFields`.
- `GET_CAT_REPLIES` — `gatsby-site/src/templates/cat-replies.js`; variables: uri: String!, offset: Int!, repliesPerPage: Int!; fragment spreads: `termSeoFields`, `CommentFields`, `PostSummaryFields`.
- `GET_CAT_TOPICS` — `gatsby-site/src/templates/cat-topics.js`; variables: uri: String!, offset: Int!, topicsPerPage: Int!; fragment spreads: `termSeoFields`, `CommentFields`.
- `GET_POSTS` — `gatsby-site/src/templates/index.js`; variables: postsPerPage: Int!, topicsPerPage: Int!, offset: Int!; fragment spreads: `CommentFields`, `PostSummaryFields`.
- `GET_POST` — `gatsby-site/src/templates/post.js`; variables: id: String!, previousPostId: String, nextPostId: String; fragment spreads: `postSeoFields`, `PostSummaryFields`, `CommentFields`.
- `GET_SHARED` — `gatsby-site/src/templates/shared.js`; variables: id: String!, previousPostId: String, nextPostId: String; fragment spreads: `postSeoFields`, `PostSummaryFields`, `CommentFields`.
- `GET_STATUS` — `gatsby-site/src/templates/status.js`; variables: id: String!, permalinkKey: String!, rootKey: String!; fragment spreads: `CommentFields`, `postSeoFields`, `PostSummaryFields`.
- `GET_TAG_INDEX` — `gatsby-site/src/templates/tag-index.js`; variables: uri: String!, offset: Int!, postsPerPage: Int!, topicsPerPage: Int!, repliesPerPage: Int!; fragment spreads: `termSeoFields`, `CommentFields`, `PostSummaryFields`.
- `GET_TAG_POSTS` — `gatsby-site/src/templates/tag-posts.js`; variables: uri: String!, offset: Int!, postsPerPage: Int!; fragment spreads: `termSeoFields`, `PostSummaryFields`.
- `GET_TAG_REPLIES` — `gatsby-site/src/templates/tag-replies.js`; variables: uri: String!, offset: Int!, repliesPerPage: Int!; fragment spreads: `termSeoFields`, `CommentFields`, `PostSummaryFields`.
- `GET_TAG_TOPICS` — `gatsby-site/src/templates/tag-topics.js`; variables: uri: String!, offset: Int!, topicsPerPage: Int!; fragment spreads: `termSeoFields`, `CommentFields`.
- `GET_TOPICS_PAGE` — `gatsby-site/src/templates/topics-archive.js`; variables: offset: Int!, topicsPerPage: Int!; fragment spreads: `CommentFields`.

## Fragment definitions found in template documents

- `termSeoFields` on `WpTaxonomySEO` in `gatsby-site/src/templates/cat-index.js`.
- `PostSummaryFields` on `WpPost` in `gatsby-site/src/templates/index.js`.
- `CommentFields` on `WpComment` in `gatsby-site/src/templates/index.js`.
- `postSeoFields` on `WpPostTypeSEO` in `gatsby-site/src/templates/index.js`.
- `postSeoFields` on `WpPostTypeSEO` in `gatsby-site/src/templates/shared.js`.
- `termSeoFields` on `WpTaxonomySEO` in `gatsby-site/src/templates/tag-index.js`.

Unique fragment names: `termSeoFields`, `PostSummaryFields`, `CommentFields`, `postSeoFields`.

Repeated fragment names across template files: `termSeoFields`, `postSeoFields`.

## Fragment spread closure

The union of fragment spread names across the 13 operations is: `termSeoFields`, `CommentFields`, `PostSummaryFields`, `postSeoFields`.

All spread names are represented by a fragment definition in the inspected template set. Gatsby's global fragment registry may make cross-file definitions valid, but this lexical check does not prove that duplicate definitions are byte-equivalent, that the build compiler accepts them, or that all fragment sources outside these 13 files have been enumerated.

## Important limits

- Nested selection paths and aliases have not yet been expanded into a canonical field-path ledger.
- Inline fragments, directives, argument values, custom scalars, and response-shape semantics are not yet modeled.
- The lexical variable scan can include commented-out variable declarations; variable inventories require a comment/string-aware GraphQL lexer before being treated as authoritative.
- The 432-file Build manifest-to-Git-blob reconciliation is a separate completed result; it does not validate query/schema equivalence.
- No WordPress GraphQL schema introspection or database access is claimed.

## Next implementation step

Implement and test a comment/string-aware GraphQL tokenizer and selection parser. Build a global fragment registry, detect duplicate-name conflicts and cycles, expand nested response paths while preserving aliases and original field names, then reconcile those paths with page-data template families. Assign each field an explicit disposition only after that comparison.
