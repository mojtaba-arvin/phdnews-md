# Analytics consent runtime contract

**Status:** Implemented as a pure load-plan descriptor; host consent policy and provider adapters remain external.  
**Source evidence:** Pinned `gatsby-site/gatsby-config.js` in `migration/snapshots/source/presentation-runtime-core.json`.  
**Source commit:** `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.  
**Build commit:** `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.

## Source configuration retained

The immutable `SOURCE_ANALYTICS_CONFIG` records:

- Microsoft Clarity project ID `a43s47cs7g` and source option `enable_on_dev_env: true`.
- Google Analytics tracking ID `UA-164064875-1`, `head: false`, `anonymize: true`, `respectDNT: true`, `defer: true`, `sampleRate: 5`, `siteSpeedSampleRate: 10`, `cookieDomain: phdnews.ir`, `enableWebVitalsTracking: true`, and `pageTransitionDelay: 0`.
- Source preconnect and DNS-prefetch entries for phdnews.github.io, cdnjs.cloudflare.com, cdn.jsdelivr.net, www.clarity.ms, and www.google-analytics.com.
- Source CSP directives for img-src, connect-src, script-src, and prefetch-src.

The IDs are source evidence only; they do not prove that either provider account is currently available or that any script can be loaded.

## Load-plan contract

`buildAnalyticsLoadPlan({ consent, runtimeMode, doNotTrack, providerAdapters })` is pure and has no browser globals, provider SDK imports, script insertion, network calls, cookies, or storage.

A provider is included only when all of the following hold:

1. The host supplies `consent.analytics === true`.
2. Runtime mode is explicitly `production` or `hosted`. Local, self-hosted, development, unknown, and omitted modes fail closed.
3. The host supplies the corresponding provider adapter.
4. The provider has a valid source-backed identifier and has not been explicitly denied in `consent.providers`.
5. Do Not Track is not active.

A successful plan returns provider options, provider-specific preconnect/DNS-prefetch hints, and only the source CSP host additions needed by those selected providers. A disabled plan returns no providers, hints, or CSP additions. Missing adapters or provider configuration are represented as blocked reasons; they do not throw or affect the core runtime.

## Privacy and consent boundary

- No consent UI or consent-state persistence contract was found in the pinned source snapshots. This module does not invent one. The host must supply a consent decision.
- The source Clarity plugin has `enable_on_dev_env: true`. The adapter deliberately does not honor that option in local/self-hosted mode; this is a local privacy policy, not source behavior.
- Google Analytics source configuration has `respectDNT: true`. The adapter also suppresses all providers when the host reports DNT.
- Clarity has no source-proven DNT behavior. Suppressing Clarity under DNT is a conservative local policy and is labeled as such in configuration and load-plan output.
- Provider adapters are host-owned. This repository does not call Microsoft or Google, create script tags, make requests, set cookies, or prove provider account availability.
- Existing source CSP and resource-hint configuration is retained as provenance. The adapter does not emit provider CSP additions or preconnects before consent.

## Verification and proof boundary

`tests/js/analytics-consent.test.mjs` runs through `tests/test_analytics_consent_runtime.py` in the canonical unittest suite. Tests cover exact IDs/options/provenance, immutable configuration, default/local mode, missing consent, explicit consent, provider-specific denial, missing adapters/configuration, DNT suppression, and conditional resource hints/CSP additions.

These tests prove only the deterministic plan. They do not prove a consent UI, legal sufficiency of a consent policy, provider account ownership, script execution, analytics events, cookies, network requests, or production headers. Providers must remain disabled until a host supplies an explicit consent policy and adapter.
