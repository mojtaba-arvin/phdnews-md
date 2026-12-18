# Taxonomy canary records

This directory contains the first five curated canonical tag records. They are a deliberately small pilot, not a claim that the full taxonomy migration is complete.

## Scope

- 5 tag records imported from the pinned taxonomy draft set.
- All five have names, route slugs, source URI locators, and source provenance.
- Four have no source meta description; those empty descriptions were omitted.
- One non-empty meta description was retained.
- Serialized Schema.org graphs, raw GraphQL projections, source usage counters, and draft-only legacy fields were excluded.
- No category was imported in this canary because the sampled category descriptions contain large HTML documents and need a reviewed semantic conversion policy.

## Identity

Canonical IDs use the versioned deterministic namespace mapping defined in [the taxonomy canonicalization contract](../../../migration/reconciliation/taxonomy-canonicalization-contract.md):

```text
tag:<first-26-hex-of-sha256(
  "p1458/phdnews" + NUL + "build_uri" + NUL + NFC(percent_decode(uri_locator))
)>
```

The original URI locator remains an explicit source identifier. This digest is a deterministic migration identity; it is not represented as a WordPress database primary key.

## Source correspondence

| Canonical record | Source draft |
|---|---|
| `tag:a2aa4f97535a24aa1b1e708f13` | `02b5e7091d3748dd1c6cd62456acfd2a.md` |
| `tag:16a837aa10ec7a24d31a6e855d` | `04679d924c09ba82387c5b74e4de8ca3.md` |
| `tag:33b1981f7bfdd10bff9e7ad0a3` | `04c3f7f0bc470bd02e5ec333320b4707.md` |
| `tag:d2f5dc07bad7c5ba7fc33a5176` | `08a3d0da6976c27fb70c84aaec5e9f3c.md` |
| `tag:d4ac08f487cbaa07fa26bd7753` | `0bc0c7e02427574427c41e9326b30cf7.md` |

The source draft directory and the extracted `content/taxonomies/tags/` records remain unchanged. Membership edges are not yet imported into the clean relationship store; that follows after all counterpart entity families have canonical IDs.


## Description disposition

One of the five canary tags (`نتایج انتخاب رشته دکتری آزاد ۱۴۰۱`) has a legacy HTML description in the source snapshot. The canary imported its identity and non-empty SEO metadata only; the HTML description was intentionally omitted from the canonical body and remains preserved in extraction evidence. It is counted among the 37 source tags with HTML descriptions, leaving 36 such tags not yet imported.
