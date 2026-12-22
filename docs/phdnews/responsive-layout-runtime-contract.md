# Responsive layout and typography runtime contract

## Canonical source records

The descriptor consumes parsed records from:

- `database/records/design/responsive-contracts/legacy-style-module.md`
- `database/records/design/responsive-contracts/navigation.md`
- `database/records/design/tokens/*.md`

The responsive contracts retain source file paths, line ranges, media queries, selector excerpts, rule states, and breakpoint token references. Design-token records retain typography, layout, breakpoint, color, and z-index values.

## Runtime API

`buildResponsiveLayoutDescriptor({ viewportWidth, responsiveContracts, designTokens })` is a pure, renderer-neutral resolver. The host supplies the viewport width and parsed canonical records; the module does not read browser globals or fetch data.

- Active `max-width` and `min-width` pixel queries are evaluated inclusively.
- Matched rules retain contract ID, rule ID, query, source path/line range, selectors, source excerpt, and breakpoint IDs.
- `documented_behavior` rules are returned separately from executable media-query rules.
- Commented-out/inactive rules are excluded and counted.
- Unsupported active queries are returned in `unresolvedRules`; they are not silently treated as matching or non-matching.
- Design-token names are mapped deterministically to `--phdnews-*` CSS variables. Conflicting values for the same variable are surfaced in `tokenConflicts`.

## Verification boundary

The Node suite covers inclusive max/min thresholds, multiple matching breakpoints, documented and commented-out rules, unsupported queries, selector extraction, CSS-variable mapping, token conflicts, and invalid viewport widths. The Python wrapper runs the Node suite in repository CI.

This module supplies a verified contract descriptor; it does not itself apply CSS, reproduce the complete Sass cascade, or claim browser screenshot/device acceptance. The host renderer must consume the returned rules and variables. Visual regression and device acceptance remain separate work.
