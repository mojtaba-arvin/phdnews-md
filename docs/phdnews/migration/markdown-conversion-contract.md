# Markdown conversion and canonical reconciliation contract

**Status:** Normative for PhDNews migration conversion and canonical promotion.

## 1. Converter behavior

- HTML strong and b elements become Markdown strong-emphasis delimiters.
- Leading and trailing ASCII spaces/tabs inside non-empty strong elements are moved to the immediately adjacent outside boundary. Source-derived boundary whitespace may be restored when the older converter had discarded it, but existing separators may never be removed.
- Whitespace-only strong elements retain their whitespace without empty emphasis delimiters; truly empty strong elements emit no delimiters.
- Leading/trailing ASCII spaces/tabs are trimmed only inside Markdown link labels generated from HTML anchors, whether the anchor is inside strong markup or strong markup is inside the anchor. Separators outside the link label, link destinations, and all non-whitespace label characters remain unchanged.
- Converter behavior is deterministic for pinned source data and tool versions.

A patch-version change is an explicit provenance-only update; promotion may accept it only when the mapping-rule version and every other record field remain identical.

Current converter versions:
- Taxonomy HTML: taxonomy-html-to-markdown/0.1.2
- Article HTML: article-html-to-markdown/0.2.2

Any behavior change requires a converter-version increment and regression fixtures for the affected HTML structure. Staging generation and its read-only determinism check must both pass.

## 2. Canonical promotion safety

Canonical Markdown is editorial source of truth; generated staging output is not allowed to overwrite it merely because a converter changed.

Promotion compares exact canonical and staged bodies. It may accept only:
- restoration/relocation of ASCII spaces/tabs at the immediate boundaries of matched strong spans, provided the staged body never removes whitespace that already separated surrounding text;
- trimming leading/trailing ASCII spaces/tabs inside an HTML-derived Markdown link label, including labels that contain strong markup; and
- removal of empty/whitespace-only strong delimiters while preserving whitespace-only content.

The comparison removes only these boundary positions from its semantic skeleton. Whitespace between words, separators outside link labels, punctuation, link destinations, non-boundary text, and all semantic content must remain identical. Fenced, inline, and indented code spans are excluded from normalization; any change inside code remains a hard mismatch. All other differences fail closed and retain the existing canonical body.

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
