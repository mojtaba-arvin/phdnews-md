# Markdown conversion and canonical reconciliation contract

**Status:** Normative for PhDNews migration conversion and canonical promotion.

## 1. Converter behavior

- HTML strong and b elements become Markdown strong-emphasis delimiters.
- Leading and trailing ASCII spaces/tabs inside a non-empty strong element are moved immediately outside the generated strong delimiters; they are not discarded, and pre-existing surrounding whitespace is preserved exactly.
- Whitespace-only strong elements emit no emphasis delimiters and retain their whitespace so adjacent text cannot be concatenated. Empty strong elements emit no delimiters.
- A strong element containing a link trims only leading/trailing ASCII spaces/tabs inside each Markdown link label. Whitespace before the link is moved outside the strong delimiters; the destination and every non-whitespace label character remain unchanged.
- Converter behavior is deterministic for pinned source data and tool versions.

A patch-version change is an explicit provenance-only update; promotion may accept it only when the mapping-rule version and every other record field remain identical.

Current converter versions:
- Taxonomy HTML: taxonomy-html-to-markdown/0.1.2
- Article HTML: article-html-to-markdown/0.2.2

Any behavior change requires a converter-version increment and regression fixtures for the affected HTML structure. Staging generation and its read-only determinism check must both pass.

## 2. Canonical promotion safety

Canonical Markdown is editorial source of truth; generated staging output is not allowed to overwrite it merely because a converter changed.

Promotion compares exact canonical and staged bodies. It may accept only:
- relocation of ASCII spaces/tabs immediately inside a matched strong delimiter to immediately before its opening or after its closing delimiter, preserving the exact whitespace characters and counts;
- removal of leading/trailing ASCII spaces/tabs inside a Markdown link label enclosed by a strong span; and
- removal of empty/whitespace-only strong delimiters while preserving the enclosed whitespace exactly.

Existing whitespace outside those boundaries is never normalized. Fenced, inline, and indented code spans are excluded from normalization; any change inside code remains a hard mismatch. No insertion or deletion of other characters, whitespace between words, punctuation change, link destination change, or semantic edit is eligible. All other differences fail closed and retain the existing canonical body.

The comparison is performed against the exact canonical and staged bodies, including terminal whitespace. This is not a blanket Markdown cleanup rule and must not approve unrelated editorial edits.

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
