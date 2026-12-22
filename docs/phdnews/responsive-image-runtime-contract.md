# Responsive image runtime contract

## Source evidence

The contract is reconstructed from the preserved source snapshots for:

- `gatsby-site/src/components/picture.js`
- `gatsby-site/src/components/post-picture.js`
- `gatsby-site/src/core/webp-cheack.js`
- `gatsby-site/src/components/style-modules/all.module.scss`

## Generic Picture

`buildPictureDescriptor` preserves the source component's props and defaults:

- The source component initially assumes WebP support (`webpSupported=true`) while its asynchronous feature check resolves. The descriptor preserves that initial default; the host should pass the resolved detection result when available. Select WebP only when the resulting flag is true and a non-empty WebP source exists; otherwise select the JPEG fallback.
- Emit the source media entry at `(max-width: 1220px)`.
- Preserve explicit alt text, optional background color, `pictureClass`, and `imgClass`.
- Default the image to 640×360 and `w-100`.
- Use `eager` only when `isEager` is true; otherwise use `lazy`.

The selected MIME type is emitted accurately (`image/webp` or `image/jpeg`). This corrects the legacy component's recorded mismatch where a WebP source was labelled `image/jpeg`.

## PostPicture

`buildPostPictureDescriptor` maps the source post fields:

- Horizontal JPEG/WebP: `post.hs.s0` / `post.hs.s1`.
- Square JPEG/WebP: `post.ss.s0` / `post.ss.s1`.
- Alt text: `post.it.alt || post.title`.
- Background color: `post.it.bc`.
- The horizontal rendition is the 640×360 lazy-loaded `img` fallback.
- When a square rendition exists, emit a 640×640 `source` for `(max-width: 460px)`.

Horizontal and square format selection is independent. This avoids the legacy failure mode where a square WebP could cause the WebP branch to render an absent horizontal WebP URL even though a horizontal JPEG fallback exists. A record without a horizontal rendition still produces no picture, matching the source guard.

## Verification boundary

The Node suite covers format selection, MIME types, dimensions, alt fallback, background color, loading, CSS classes, the 460px media condition, missing variants, and independent horizontal/square fallback. The Python wrapper runs it in the repository test suite.

These tests validate the renderer-neutral descriptor contract. They do not claim real-browser media-query selection, screenshot/visual regression, or device acceptance; those require a host renderer and browser integration.
