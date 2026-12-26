# Markdown conversion and canonical reconciliation contract

**Status:** Normative for PhDNews migration conversion and canonical promotion.

## 1. Converter behavior

- HTML strong and b elements become Markdown strong-emphasis delimiters.
- Leading and trailing spaces inside a non-empty strong element are removed; surrounding text outside the element is preserved.
- Whitespace-only/empty strong elements must not trim or otherwise mutate adjacent text.
- A strong element containing a link may trim whitespace at the beginning of the link label, but must preserve the link destination and all non-whitespace label text.
- Converter behavior is deterministic for pinned source data and tool versions.

A patch-version change is an explicit provenance-only update; promotion may accept it only when the mapping-rule version and every other record field remain identical.

Current converter versions:
- Taxonomy HTML: taxonomy-html-to-markdown/0.1.1
- Article HTML: article-html-to-markdown/0.2.1

Any behavior change requires a converter-version increment and regression fixtures for the affected HTML structure. Staging generation and its read-only determinism check must both pass.

## 2. Canonical promotion safety

Canonical Markdown is editorial source of truth; generated staging output is not allowed to overwrite it merely because a converter changed.

Promotion may accept a body difference only when every edit is a deletion of ASCII space or tab that is proven to be:
- immediately inside an existing Markdown strong delimiter;
- immediately after the opening **[ of a bold link label; and
- outside fenced, inline, or indented code spans.

No insertion, replacement, word/punctuation change, link destination change, or whitespace change outside those exact boundaries is eligible for normalization. All other differences fail closed and retain the existing canonical body.

The comparison is performed against the exact canonical and staged bodies. The accepted normalization is not a blanket Markdown cleanup rule and must not be used to approve unrelated editorial edits.

## 3. Required regression coverage

Tests must cover:
- leading and trailing whitespace inside strong elements;
- bold links with leading whitespace in their labels;
- nested/adjacent strong delimiters and empty strong elements;
- preservation of whitespace outside empty strong elements;
- unchanged inline/fenced code and rejection of code-content normalization;
- rejection of semantic text changes and whitespace changes outside the permitted boundaries.

## 4. Acceptance evidence

A converter/promotion change is complete only when:
1. converter version metadata is updated;
2. taxonomy and article staging is deterministic;
3. canonical promotion and deterministic promotion read-back pass;
4. the complete repository test suite passes; and
5. the pinned consumer and consolidated database validation pass on the exact PR head.
## 5. Distribution

This contract is included in the `public-agent-skills` distributable package, version 2. The package-integrity manifest must include this document and be versioned whenever package membership changes.
