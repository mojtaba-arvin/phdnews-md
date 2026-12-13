# PWA and generated service-worker contract

## Pinned evidence
- Gatsby source: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Public Build: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Generated worker: `gatsby-site/public/sw.js` (4,898 bytes in the pinned Build)

## Confirmed behavior
- Gatsby Manifest config declares Persian/RTL metadata, standalone display, root scope and a homescreen tracking URL.
- `gatsby-plugin-offline` is enabled without explicit options.
- `gatsby-browser.js` registers `/sw.js` on route updates and requests an update.
- The worker uses Workbox 4.3.1, precaches core bundles, manifest and offline shell, and installs CacheFirst/StaleWhileRevalidate routes.
- Offline navigation uses stored per-path resource lists and serves the app-shell fallback only when the app bundle and every required resource are cached; otherwise it falls back to network fetch.
- The worker exposes message APIs to set/clear path resources and enable/disable the offline shell.
- Update-ready sets a DOM marker; TopNav polls it and reloads when true. The older confirmation dialog is commented out.

## Risks and evidence limits
- Two defensive-validation gaps are visible in generated worker code: unknown `gatsbyApi` values and malformed API paths can throw. These are recorded as source risks, not changed in the legacy artifact.
- Content-hashed bundle names and precache revisions are generated build outputs; they must not be copied as stable configuration into the new system.
- Browser offline/update/cache behavior has not been exercised. The source contract is not runtime verification.
