# Media rendition field mapping and consumer contract

## Exact field coverage
- 122 media-rendition GraphQL field occurrences across 42 unique source field paths.
- All 122 occurrences mapped; zero unmatched.
- Orientation groups: vertical 24, horizontal 50, square 48.
- Formats: 61 JPEG, 61 WebP.
- Context owners: article 70, related-article projection 50, site topic configuration 2.
- Dimension groups: vertical 500×889; horizontal 640×360 and 1280×720; square 640×640 and 1280×1280.

## Consumer contract
The pinned source components establish:
- Vertical 500×889 is used for the article sidebar image and vertical TopLatest cards.
- Horizontal 640×360 is the primary card image.
- Square 640×640 is a narrow-screen source at max-width 460px.
- 1280×720 and 1280×1280 are preferred open-image link targets, falling back to 640×360 and 640×640 respectively; they are not normal display srcset entries in the inspected consumer.
- WebP feature detection selects WebP when supported and JPG otherwise. Both variants are required. Images are lazy-loaded except when explicitly marked eager.
- A static implementation risk exists: `Picture` declares `type="image/jpeg"` for its WebP source element. This is recorded as legacy behavior/defect, not silently corrected in the migration map.

## Asset migration boundary
This stage maps the 122 rendition URL fields structurally. It does not extract every per-record URL value or copy all news-content binaries. The 30 binary files already copied in PR #41 are brand/ad creatives and icon fonts; they are not the article content rendition set. Per-record URL extraction, source media repository path resolution, binary download/hash, rendition-family grouping and local path mapping remain open.

## Ledger progress
- Total GraphQL ledger: 1,719.
- Mapped: 1,505.
- Unresolved: 214 (SEO 129, subscription 24, query connections 25, FAQ 8, topic configuration 7, site configuration 21).
