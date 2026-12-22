# Renderer-neutral PWA runtime

This directory implements the PWA slice of issue #148 without requiring Gatsby or Workbox at runtime.

## Deployment contract

Publish these files at the web origin root:

- Copy **sw.js** to **/sw.js**.
- Copy **manifest.webmanifest** to **/manifest.webmanifest**.
- Copy **offline.html** to **/offline.html**.
- Materialize the icon files at **/ico/{48,72,96,144,192,256,384,512}.png**.

Add the manifest link and theme color to the host document:

~~~html
<link rel="manifest" href="/manifest.webmanifest">
<meta name="theme-color" content="#1e2a5a">
~~~

Import **registerPwa** from register.js and call it on route updates. Install **watchForUpdateAndReload** once from the app shell if the host should preserve the legacy one-second update-marker polling behavior. The registration helper sets **data-update-available="true"** and dispatches **phdnews:pwa-update-ready** when an update is ready.

For each route, the host renderer should send the service worker a **setPathResources** message containing the route pathname and the same-origin resources needed to render that route:

~~~js
sendPwaMessage({
  gatsbyApi: "setPathResources",
  path: window.location.pathname,
  resources: ["/data/articles/index.json", "/static/app.css"]
});
~~~

The worker serves /offline.html for a navigation only when the root app shell and every registered route resource are already cached. Otherwise it attempts the normal network navigation. **disableOfflineShell** and **enableOfflineShell** messages preserve the legacy control surface.

## Cache behavior

- **/**, **/offline.html**, and the manifest are precached. A build may append stable same-origin URLs through **self.__PHDNEWS_PRECACHE_URLS**; do not embed content-hashed bundle names in source.
- JavaScript, CSS, and **/static/** resources use CacheFirst.
- **/page-data/*.json** and **/data/*.json** use StaleWhileRevalidate.
- Image, font, JSON, CSS, and JavaScript extensions use StaleWhileRevalidate after the CacheFirst and data routes.
- Only same-origin GET requests are cached. Google Fonts and other external services are intentionally not required; self-hosted fonts are served as same-origin assets.
- The source configuration does not establish explicit cache expiry or entry limits, so this implementation does not invent them. Browser quota/eviction and real-device offline/update behavior still require browser integration tests.

## Runtime test coverage

The Python PWA contract suite also runs the Node built-in test harness at
`tests/js/pwa-runtime.test.mjs`. It executes the service worker in an isolated
JavaScript VM with deterministic Cache Storage and IndexedDB shims and verifies:

- install precache and activation cleanup without deleting unrelated caches;
- route-resource registration and the all-resources-cached offline-shell rule;
- same-origin validation and graceful IndexedDB quota failures;
- CacheFirst and StaleWhileRevalidate behavior, including Cache Storage quota
  failures that must not suppress a successful network response;
- API allowlisting and the same-origin GET interception boundary;
- registration update readiness, waiting-worker events, update polling/reload, and safe message dispatch.

These are reproducible runtime simulations, not a real browser. They do not claim
to reproduce browser-specific quota/eviction policy, installability prompts, or
device-level offline/update behavior; those still require deployment-level
browser verification.

## Source fidelity and intentional adaptation

The behavior is reconstructed from Gatsby source commit **1f40bbc99331b82e53b96a21c5b09a392fe1a2d4** and Build commit **31e75b2f20d89b7b19db34a005246ea83cd8fae3**, recorded in migration/reports/pwa-service-worker-contract.md.

The original generated worker used Workbox 4.3.1, a content-hashed app bundle, and idb-keyval. This implementation uses native Cache Storage and IndexedDB, keeps the four message API names, preserves skipWaiting/clients.claim, and validates unknown message names and malformed internal API paths instead of throwing.

The original manifest pointed related_applications at the external original-host manifest. This local/self-hosted manifest uses the same-origin /manifest.webmanifest URL so the runtime has no hard dependency on the original host.

The source manifest lists eight maskable icons. Their exact PNG bytes are now materialized under `runtime/pwa/ico/` from the pinned source commit. The PWA tests verify each file's Git blob SHA and pixel dimensions against the source asset inventory. Copy these files to `/ico/` when publishing the runtime at the web origin root. This completes the icon-asset prerequisite; browser/device installability and offline/update behavior still require deployment-level verification.

| Size | Source asset path | Git blob SHA |
|---:|---|---|
| 48 | gatsby-site/static/ico/48.png | c82fd806e110b7dbcbdfbf0e2a9ee8b4dd5ea455 |
| 72 | gatsby-site/static/ico/72.png | 2a3f2eb09f1108063a7426bc0f35670b7c5a24a8 |
| 96 | gatsby-site/static/ico/96.png | 03ac403725f13c75c760d7f00084fb2150891295 |
| 144 | gatsby-site/static/ico/144.png | eeafa0104bc4eeda6e2a0673b1ba2ce56cebb864 |
| 192 | gatsby-site/static/ico/192.png | d7911bdee3fda6ba20bf3830a7c3cf85c50c71b3 |
| 256 | gatsby-site/static/ico/256.png | 33af5728660c4b3427c9c8bdfa5ae182fb2f4c08 |
| 384 | gatsby-site/static/ico/384.png | d6ec02db38619def63b48ff2d113e554e25bf93e |
| 512 | gatsby-site/static/ico/512.png | 6631f7a2806f19e20d6233a75264f5893a982054 |

This is a PWA foundation, not completion of the 23-row runtime behavior ledger. Download/copy/share, comments/subscriptions, navigation, forms, and browser-level offline/update/quota tests remain tracked by issue #148.
