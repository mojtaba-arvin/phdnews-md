import assert from "node:assert/strict";
import test from "node:test";
import {
  SOURCE_ANALYTICS_CONFIG,
  buildAnalyticsLoadPlan,
} from "../../runtime/interactions/analytics-consent.mjs";

test("source provider identifiers, options, and provenance are exact and immutable", () => {
  assert.equal(SOURCE_ANALYTICS_CONFIG.provenance.sourcePath, "gatsby-site/gatsby-config.js");
  assert.equal(SOURCE_ANALYTICS_CONFIG.provenance.sourceCommit, "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4");
  assert.equal(SOURCE_ANALYTICS_CONFIG.provenance.buildCommit, "31e75b2f20d89b7b19db34a005246ea83cd8fae3");
  assert.deepEqual(SOURCE_ANALYTICS_CONFIG.providers.clarity.sourceOptions, {
    clarity_project_id: "a43s47cs7g",
    enable_on_dev_env: true,
  });
  assert.deepEqual(SOURCE_ANALYTICS_CONFIG.providers.googleAnalytics.sourceOptions, {
    trackingId: "UA-164064875-1",
    head: false,
    anonymize: true,
    respectDNT: true,
    pageTransitionDelay: 0,
    defer: true,
    sampleRate: 5,
    siteSpeedSampleRate: 10,
    cookieDomain: "phdnews.ir",
    enableWebVitalsTracking: true,
  });
  assert.equal(Object.isFrozen(SOURCE_ANALYTICS_CONFIG), true);
  assert.equal(Object.isFrozen(SOURCE_ANALYTICS_CONFIG.providers.clarity.sourceOptions), true);
  assert.equal(Object.isFrozen(SOURCE_ANALYTICS_CONFIG.providers.googleAnalytics.sourceOptions), true);
  assert.deepEqual(SOURCE_ANALYTICS_CONFIG.sourceResourceHints.preconnect.map(item => item.domain), [
    "https://phdnews.github.io",
    "https://cdnjs.cloudflare.com",
    "https://cdn.jsdelivr.net",
    "https://www.clarity.ms",
    "https://www.google-analytics.com",
  ]);
  assert.deepEqual(SOURCE_ANALYTICS_CONFIG.sourceSecurityPolicy, {
    "img-src": "'self' data: phdnews.github.io *.google-analytics.com *.googletagmanager.com *.clarity.ms",
    "connect-src": "'self' *.phdnews.workers.dev",
    "script-src": "'self' *.google-analytics.com *.googletagmanager.com *.clarity.ms",
    "prefetch-src": "'self' phdnews.github.io cdnjs.cloudflare.com cdn.jsdelivr.net *.google-analytics.com *.googletagmanager.com *.clarity.ms",
  });
  assert.deepEqual(SOURCE_ANALYTICS_CONFIG.sourceResourceHints.dnsPrefetch, SOURCE_ANALYTICS_CONFIG.sourceResourceHints.preconnect);
});

test("default and local/self-hosted modes emit no provider scripts, requests, preconnects, or CSP additions", () => {
  const defaultPlan = buildAnalyticsLoadPlan();
  const localWithConsent = buildAnalyticsLoadPlan({
    consent: { analytics: true },
    runtimeMode: "local",
    providerAdapters: { clarity: true, googleAnalytics: true },
  });
  for (const plan of [defaultPlan, localWithConsent]) {
    assert.equal(plan.enabled, false);
    assert.equal(plan.status, "local_mode_disabled");
    assert.deepEqual(plan.providers, []);
    assert.deepEqual(plan.resourceHints, { preconnect: [], dnsPrefetch: [] });
    assert.deepEqual(plan.cspAdditions, {});
  }
});

test("missing consent blocks all analytics even in hosted production mode", () => {
  const plan = buildAnalyticsLoadPlan({
    runtimeMode: "production",
    providerAdapters: { clarity: true, googleAnalytics: true },
  });
  assert.equal(plan.enabled, false);
  assert.equal(plan.status, "consent_not_granted");
  assert.deepEqual(plan.providers, []);
  assert.deepEqual(plan.resourceHints.preconnect, []);
});

test("explicit analytics consent and available adapters produce a source-backed load plan", () => {
  const plan = buildAnalyticsLoadPlan({
    consent: { analytics: true },
    runtimeMode: "production",
    providerAdapters: { clarity: true, googleAnalytics: true },
  });
  assert.equal(plan.enabled, true);
  assert.equal(plan.status, "ready");
  assert.deepEqual(plan.providers.map(provider => provider.key), ["clarity", "googleAnalytics"]);
  assert.equal(plan.providers[0].projectId, "a43s47cs7g");
  assert.equal(plan.providers[0].options.enable_on_dev_env, true);
  assert.equal(plan.providers[1].trackingId, "UA-164064875-1");
  assert.equal(plan.providers[1].options.respectDNT, true);
  assert.equal(plan.providers[1].options.anonymize, true);
  assert.equal(plan.providers[1].options.defer, true);
  assert.deepEqual(plan.resourceHints.preconnect.map(item => item.href), [
    "https://www.clarity.ms",
    "https://www.google-analytics.com",
  ]);
  assert.deepEqual(plan.resourceHints.dnsPrefetch.map(item => item.href), [
    "https://www.clarity.ms",
    "https://www.google-analytics.com",
  ]);
  assert.deepEqual(plan.cspAdditions["script-src"], [
    "*.clarity.ms",
    "*.google-analytics.com",
    "*.googletagmanager.com",
  ]);
  assert.equal(plan.provenance.sourceCommit, SOURCE_ANALYTICS_CONFIG.provenance.sourceCommit);
});

test("provider-specific denial suppresses only that provider", () => {
  const plan = buildAnalyticsLoadPlan({
    consent: { analytics: true, providers: { clarity: false, googleAnalytics: true } },
    runtimeMode: "hosted",
    providerAdapters: { clarity: true, googleAnalytics: true },
  });
  assert.equal(plan.enabled, true);
  assert.deepEqual(plan.providers.map(provider => provider.key), ["googleAnalytics"]);
  assert.deepEqual(plan.resourceHints.preconnect.map(item => item.href), [
    "https://www.google-analytics.com",
  ]);
  assert.deepEqual(plan.blockedProviders, [{ key: "clarity", reason: "provider_consent_denied" }]);
  assert.deepEqual(plan.cspAdditions["script-src"], [
    "*.google-analytics.com",
    "*.googletagmanager.com",
  ]);
});

test("Do Not Track suppresses every provider, including Clarity under the conservative local policy", () => {
  for (const dnt of [true, 1, "1", "yes"]) {
    const plan = buildAnalyticsLoadPlan({
      consent: { analytics: true },
      runtimeMode: "production",
      doNotTrack: dnt,
      providerAdapters: { clarity: true, googleAnalytics: true },
    });
    assert.equal(plan.enabled, false);
    assert.equal(plan.status, "do_not_track_enabled");
    assert.deepEqual(plan.providers, []);
    assert.deepEqual(plan.resourceHints.preconnect, []);
  }
  assert.equal(SOURCE_ANALYTICS_CONFIG.providers.clarity.policy.doNotTrackSourceProven, false);
  assert.equal(SOURCE_ANALYTICS_CONFIG.providers.googleAnalytics.policy.doNotTrackSourceProven, true);
});

test("missing provider adapters or provider configuration fail closed without throwing", () => {
  const noAdapters = buildAnalyticsLoadPlan({
    consent: { analytics: true },
    runtimeMode: "production",
  });
  assert.equal(noAdapters.enabled, false);
  assert.equal(noAdapters.status, "no_provider_adapter_or_configuration");
  assert.deepEqual(noAdapters.providers, []);
  assert.deepEqual(noAdapters.resourceHints.preconnect, []);
  assert.equal(noAdapters.blockedProviders.length, 2);

  const missingConfig = buildAnalyticsLoadPlan({
    consent: { analytics: true },
    runtimeMode: "production",
    providerAdapters: { clarity: true, googleAnalytics: true },
    config: null,
  });
  assert.equal(missingConfig.enabled, false);
  assert.equal(missingConfig.status, "no_provider_adapter_or_configuration");
  assert.equal(missingConfig.provenance, null);
});

test("an unknown runtime mode is disabled by default", () => {
  const plan = buildAnalyticsLoadPlan({
    consent: { analytics: true },
    runtimeMode: "development",
    providerAdapters: { clarity: true, googleAnalytics: true },
  });
  assert.equal(plan.enabled, false);
  assert.equal(plan.status, "local_mode_disabled");
});
