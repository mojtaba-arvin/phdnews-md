# Canonical design-system promotion

## Source boundary

- Source repository: `p1458/phdnews`
- Source commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Build commit: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Source styles: 31 SCSS files under `gatsby-site/src/scss/` (nine application files and 22 vendor files).
- Additional application style module: `gatsby-site/src/components/style-modules/all.module.scss`.
- Rendering inventory: 13 Gatsby templates. They are source consumers, not a future runtime dependency.

## Canonical records

The deterministic promoter creates 61 design tokens, one legacy theme, two responsive contracts, and 83 typed relationships.

- Forty-four unique source tokens are retained from the staged set after two duplicate staging records are deduplicated.
- The two staging records named `breakpoint.max-width-1300px` and `breakpoint.max-width-600px` actually duplicate `$page-container-max-width` and `$timeline-container-max-width`. Their theme references map to the existing sizing tokens; they are not treated as media breakpoints.
- Seventeen active width breakpoints are extracted from `all.module.scss`: 315, 355, 370, 436, 460, 468, 490, 564, 666, 768, 900, 1120, 1180, 1300, 1500, 1720, and 2100 px.
- The legacy theme retains mode `unknown` and references all 61 tokens. No dark or high-contrast variant is inferred.
- The style-module responsive contract retains all 30 media blocks: 25 active and five commented out. Three widths (320, 618, 1160 px) occur only in commented-out rules. Two retina rules and one standalone-display rule have no width breakpoint.
- The navigation responsive contract references five source breakpoints (1300, 666, 436, 900, 490 px), preserves the source footer action-strip behavior, and leaves the empty top-navigation breakpoint field empty.
- Relationships comprise 61 theme-to-token links, 17 style-module breakpoint links, and five navigation breakpoint links.

## Explicit exclusions and corrections

- All 22 vendor SCSS files remain source evidence and are excluded from application design-token promotion. The vendor FontAwesome reduced-motion media query is recorded as a vendor exclusion.
- Component-specific literal declarations in `all.module.scss` remain in the pinned source stylesheet when they have no shared source token identity. The report inventories their property counts and representative source lines rather than inventing global tokens.
- No global spacing, radius, or shadow token identity was found in the reusable Sass variables or CSS custom properties. These categories remain explicitly empty; component literals remain preserved.
- Five commented-out media rules are retained as commented evidence, not active responsive behavior.
- The earlier 19-value width summary mixed utility-class max-width values (including 488 and 634 px) with media breakpoints and missed active 315 and 2100 px rules. The corrected audit distinguishes the 17 active media-query widths from component sizing utilities.
- The 1300 px page-container and 600 px timeline-container values are sizing tokens, not breakpoints.

## Validation

- The promoter is deterministic and refuses to overwrite a differing canonical record.
- Theme token references and both top-level and per-rule responsive breakpoint references are schema-validated.
- All source pins, 31 SCSS paths, 13 template paths, active/commented media rules, vendor exclusions, token category counts, and relationship counts are recorded in `design-system-promotion-report.json`.
- Gatsby remains a migration/source boundary only. The canonical Markdown database remains independent of any renderer or build system.
