const SOURCE_PROVENANCE = {
  sourcePath: "gatsby-site/gatsby-config.js",
  sourceCommit: "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
  buildCommit: "31e75b2f20d89b7b19db34a005246ea83cd8fae3",
};

function deepFreeze(value) {
  if (!value || typeof value !== "object" || Object.isFrozen(value)) return value;
  for (const child of Object.values(value)) deepFreeze(child);
  return Object.freeze(value);
}

/**
 * Immutable transcription of the pinned source configuration.
 * These identifiers are evidence, not proof of an active provider account.
 */
export const SOURCE_ANALYTICS_CONFIG = deepFreeze({
  provenance: SOURCE_PROVENANCE,
  providers: {
    clarity: {
      provider: "microsoft-clarity",
      projectId: "a43s47cs7g",
      sourceOptions: {
        clarity_project_id: "a43s47cs7g",
        enable_on_dev_env: true,
      },
      resourceHintDomain: "https://www.clarity.ms",
      cspHosts: ["*.clarity.ms"],
      policy: {
        doNotTrack: "conservative_local_suppression",
        doNotTrackSourceProven: false,
      },
    },
    googleAnalytics: {
      provider: "google-analytics",
      trackingId: "UA-164064875-1",
      sourceOptions: {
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
      },
      resourceHintDomain: "https://www.google-analytics.com",
      cspHosts: ["*.google-analytics.com", "*.googletagmanager.com"],
      policy: {
        doNotTrack: "source_respectDNT_and_global_suppression",
        doNotTrackSourceProven: true,
      },
    },
  },
  sourceResourceHints: {
    preconnect: [
      { domain: "https://phdnews.github.io", crossOrigin: false },
      { domain: "https://cdnjs.cloudflare.com", crossOrigin: false },
      { domain: "https://cdn.jsdelivr.net", crossOrigin: false },
      { domain: "https://www.clarity.ms", crossOrigin: false },
      { domain: "https://www.google-analytics.com", crossOrigin: false },
    ],
    dnsPrefetch: [
      { domain: "https://phdnews.github.io", crossOrigin: false },
      { domain: "https://cdnjs.cloudflare.com", crossOrigin: false },
      { domain: "https://cdn.jsdelivr.net", crossOrigin: false },
      { domain: "https://www.clarity.ms", crossOrigin: false },
      { domain: "https://www.google-analytics.com", crossOrigin: false },
    ],
  },
  sourceSecurityPolicy: {
    "img-src": "'self' data: phdnews.github.io *.google-analytics.com *.googletagmanager.com *.clarity.ms",
    "connect-src": "'self' *.phdnews.workers.dev",
    "script-src": "'self' *.google-analytics.com *.googletagmanager.com *.clarity.ms",
    "prefetch-src": "'self' phdnews.github.io cdnjs.cloudflare.com cdn.jsdelivr.net *.google-analytics.com *.googletagmanager.com *.clarity.ms",
  },
});

function isDoNotTrackEnabled(value) {
  return value === true || value === 1 || value === "1" || value === "yes";
}

function adapterIsAvailable(adapter) {
  return adapter === true
    || typeof adapter === "function"
    || (adapter !== null && typeof adapter === "object");
}

function providerIsConfigured(key, config) {
  if (!config || typeof config !== "object") return false;
  if (key === "clarity") return typeof config.projectId === "string" && config.projectId.length > 0;
  if (key === "googleAnalytics") return typeof config.trackingId === "string" && config.trackingId.length > 0;
  return false;
}

function emptyPlan(status, runtimeMode, config) {
  return {
    enabled: false,
    status,
    runtimeMode,
    providers: [],
    resourceHints: { preconnect: [], dnsPrefetch: [] },
    cspAdditions: {},
    blockedProviders: [],
    policy: {
      explicitConsentRequired: true,
      localModeDisabledByDefault: true,
      doNotTrackSuppressesAll: true,
      clarityDoNotTrackIsConservativeLocalPolicy: true,
    },
    provenance: config?.provenance || null,
  };
}

/**
 * Create a side-effect-free analytics load plan. A host must provide consent,
 * a production/hosted mode, and an adapter for each provider. No scripts or
 * requests are performed by this module.
 */
export function buildAnalyticsLoadPlan({
  consent,
  runtimeMode = "local",
  doNotTrack = false,
  providerAdapters = {},
  config = SOURCE_ANALYTICS_CONFIG,
} = {}) {
  const mode = typeof runtimeMode === "string" ? runtimeMode : "local";
  if (mode !== "production" && mode !== "hosted") {
    return emptyPlan("local_mode_disabled", mode, config);
  }
  if (!consent || consent.analytics !== true) {
    return emptyPlan("consent_not_granted", mode, config);
  }
  if (isDoNotTrackEnabled(doNotTrack)) {
    return emptyPlan("do_not_track_enabled", mode, config);
  }

  const providers = [];
  const preconnect = [];
  const dnsPrefetch = [];
  const scriptHosts = new Set();
  const imageHosts = new Set();
  const prefetchHosts = new Set();
  const blockedProviders = [];

  for (const key of ["clarity", "googleAnalytics"]) {
    const provider = config?.providers?.[key];
    if (consent.providers && consent.providers[key] === false) {
      blockedProviders.push({ key, reason: "provider_consent_denied" });
      continue;
    }
    if (!providerIsConfigured(key, provider)) {
      blockedProviders.push({ key, reason: "provider_configuration_missing" });
      continue;
    }
    if (!adapterIsAvailable(providerAdapters?.[key])) {
      blockedProviders.push({ key, reason: "provider_adapter_unavailable" });
      continue;
    }

    providers.push({
      key,
      provider: provider.provider,
      projectId: provider.projectId || null,
      trackingId: provider.trackingId || null,
      options: { ...provider.sourceOptions },
      policy: { ...provider.policy },
    });
    if (provider.resourceHintDomain) {
      preconnect.push({ href: provider.resourceHintDomain, crossOrigin: false });
      dnsPrefetch.push({ href: provider.resourceHintDomain });
    }
    for (const host of provider.cspHosts || []) {
      scriptHosts.add(host);
      imageHosts.add(host);
      prefetchHosts.add(host);
    }
  }

  if (providers.length === 0) {
    const plan = emptyPlan("no_provider_adapter_or_configuration", mode, config);
    plan.blockedProviders = blockedProviders;
    return plan;
  }

  const cspAdditions = {
    "img-src": Array.from(imageHosts),
    "script-src": Array.from(scriptHosts),
    "prefetch-src": Array.from(prefetchHosts),
  };
  return {
    enabled: true,
    status: "ready",
    runtimeMode: mode,
    providers,
    resourceHints: {
      preconnect: preconnect.filter((item, index, list) => list.findIndex(value => value.href === item.href) === index),
      dnsPrefetch: dnsPrefetch.filter((item, index, list) => list.findIndex(value => value.href === item.href) === index),
    },
    cspAdditions,
    blockedProviders,
    policy: {
      explicitConsentRequired: true,
      localModeDisabledByDefault: true,
      doNotTrackSuppressesAll: true,
      clarityDoNotTrackIsConservativeLocalPolicy: true,
    },
    provenance: config.provenance,
  };
}
