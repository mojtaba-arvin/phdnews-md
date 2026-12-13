# Remote creative media and icon-font asset snapshot

## Pinned sources
- Gatsby source: `p1458/phdnews@1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Media repository: `phdnews/m@6584e2c43e3fb81e7c1d1195af5d415eee057870`

## Copied bytes
- 30 binary assets copied into `migration/assets/legacy/phdnews-m/docs/`.
- Total: 934,867 bytes.
- Types: images (JPEG/WebP/PNG/SVG), icon font (EOT/TTF/WOFF/WOFF2) and one MP4.
- The full source Git blob SHA was checked against the destination blob SHA for each file: 30/30 exact matches, zero mismatches.
- Image rendition families retained include the Ad1 article creative at 480×211, 640×360, 640×640, 500×889 and 1280×720 in both JPEG and WebP, plus avatar, logo, interview, subscription and footer-banner variants.

## Remaining external fonts
Eight Vazir font variants referenced by `gatsby-site/static/fonts/f.css` remain hosted by cdnjs (Regular/Bold × EOT/WOFF2/WOFF/TTF). They are explicitly listed in the asset manifest as unresolved external dependencies; no substitution is inferred.

## Integrity boundary
The copied binaries are exact to the pinned `phdnews/m` Git blobs. Git blob SHA-1 equality is the verification used here; this is not an independent SHA-256 digest. The source URLs have not been rewritten in Gatsby snapshots or canonical Markdown. Local asset mapping and runtime loading decisions remain future migration work.
