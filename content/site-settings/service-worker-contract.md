---
{
  "id": "site_setting:service-worker-contract",
  "type": "site_setting",
  "schema_version": 1,
  "key": "service_worker_contract",
  "value_type": "object",
  "value": {
    "schema_version": "1.0.0",
    "source_pins": {
      "gatsby_source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
      "public_build_commit": "31e75b2f20d89b7b19db34a005246ea83cd8fae3"
    },
    "evidence": {
      "source_config": "gatsby-site/gatsby-config.js",
      "source_browser": "gatsby-site/gatsby-browser.js",
      "built_worker": "gatsby-site/public/sw.js",
      "built_worker_bytes": 4898
    },
    "manifest": {
      "name": "پی اچ دی نیوز",
      "short_name": "PhD News",
      "categories": [
        "news",
        "education",
        "social"
      ],
      "language": "fa",
      "direction": "rtl",
      "description": "اپلیکیشن سبک و سریع پی اچ دی نیوز برای پیگیری آخرین اخبار و اطلاعیه های آزمون دکتری و دکتری بدون آزمون",
      "start_url": "/?utm_source=homescreen&utm_medium=pwa&utm_campaign=start",
      "scope": "/",
      "related_webapp": "https://phdnews.ir/manifest.json",
      "background_color": "#ffffff",
      "theme_color": "#1e2a5a",
      "display": "standalone",
      "icon_purpose": "any maskable",
      "note": "Full icon list is retained in the pinned gatsby-config source snapshot; do not infer missing icon renditions."
    },
    "registration": {
      "hook": "onRouteUpdate",
      "script": "/sw.js",
      "behavior": "navigator.serviceWorker.register('/sw.js').then(reg => reg.update())",
      "update_ready": "sets #___gatsby data-update-available=true",
      "user_refresh": "TopNav polls marker every 1 second and reloads when true",
      "legacy_confirm_dialog": "commented out"
    },
    "build_plugin": {
      "plugin": "gatsby-plugin-offline",
      "enabled_in_pinned_config": true,
      "explicit_options": null,
      "generated_workbox_version": "4.3.1",
      "generated_idb_keyval": "3.2.0-iife.min.js"
    },
    "worker_runtime": {
      "cache_prefix": "gatsby-plugin-offline",
      "lifecycle": [
        "skipWaiting",
        "clientsClaim"
      ],
      "precache_base_entries": [
        "webpack-runtime-42198bba501f431f3fa0.js",
        "framework-63da2bd2884395c83a11.js",
        "styles.ba240e65f3a4c4933949.css",
        "app-97ca6f157d178d9bea27.js",
        "offline-plugin-app-shell-fallback/index.html",
        "component---cache-caches-gatsby-plugin-offline-app-shell-js-5536081ed6c8c6868781.js",
        "polyfill-3fefba2e3cb7aafe0495.js",
        "manifest.webmanifest"
      ],
      "strategies": [
        {
          "match": "*.js, *.css and static/*",
          "strategy": "CacheFirst"
        },
        {
          "match": "/page-data/*.json",
          "strategy": "StaleWhileRevalidate"
        },
        {
          "match": "image, font, JS, JSON and CSS extensions",
          "strategy": "StaleWhileRevalidate"
        },
        {
          "match": "Google Fonts CSS",
          "strategy": "StaleWhileRevalidate"
        }
      ],
      "message_api": {
        "setPathResources": "persist resources for a pathname in idb-keyval",
        "clearPathResources": "clear idb-keyval store",
        "enableOfflineShell": "enable offline navigation shell",
        "disableOfflineShell": "disable offline navigation shell"
      },
      "navigation_fallback": "When offline shell is enabled, return network response unless pathname resources exist and app bundle plus every required resource are cached; otherwise serve offline-plugin-app-shell-fallback/index.html.",
      "api_route": "/.gatsby-plugin-offline:* supports internal message APIs and optional redirect to last navigation URL."
    },
    "observed_risks": [
      {
        "risk": "Unknown gatsbyApi message names index MessageAPI without an explicit allowlist check and may throw.",
        "classification": "static-code risk; runtime not tested"
      },
      {
        "risk": "handleAPIRequest assumes pathname.match(/:(.+)/) succeeds; malformed internal API paths may throw.",
        "classification": "static-code risk; runtime not tested"
      },
      {
        "risk": "The worker precache manifest embeds content-hashed bundle names and a generated fallback revision; these must be regenerated from a target build, not copied as canonical constants.",
        "classification": "build-artifact coupling"
      },
      {
        "risk": "The configured plugin has no explicit cache/icon options; Gatsby/Workbox defaults and generated resource messages affect actual cache coverage.",
        "classification": "configuration boundary"
      }
    ],
    "unverified": [
      "No browser offline/online transition test performed.",
      "No update lifecycle test performed.",
      "No cache quota/eviction test performed.",
      "No inspection of every generated resource-message producer yet.",
      "No icon bytes or manifest output byte-for-byte reconciliation."
    ]
  },
  "scope": "global",
  "status": "active",
  "provenance": {
    "origin": "legacy_migration",
    "recorded_at": "2026-12-18T00:00:00Z",
    "extraction_run": "phdnews-canonical-promotion-build-31e75b2f",
    "source_repository": "p1458/phdnews",
    "source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
    "source_build_commit": "31e75b2f20d89b7b19db34a005246ea83cd8fae3",
    "source_path": "migration/inventory/runtime-behaviors/service-worker-contract.json",
    "extractor_version": "canonical-markdown-promoter/1",
    "mapping_rule_version": "build-to-canonical/1"
  },
  "legacy": {
    "evidence_type": "observed_service_worker_contract"
  }
}
---
