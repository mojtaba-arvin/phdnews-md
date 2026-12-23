import assert from "node:assert/strict";
import test from "node:test";
import { buildSeoMetadataDescriptor } from "../../runtime/interactions/seo-metadata.mjs";

const site = {
  siteUrl: "https://phdnews.ir",
  domain: "phdnews.ir",
  siteName: "پی اچ دی نیوز",
  siteImage: "https://phdnews.github.io/m/l/1024x576/phd-news-logo.png",
  twitterSite: "phdnews_ir",
  instagram: "https://www.instagram.com/phdnews.ir/",
};

const record = {
  id: "article:01e9",
  type: "article",
  title: "Article title",
  reading_time_minutes: 4,
  seo: {
    title: "SEO title",
    meta_description: "SEO description",
    canonical_url: "https://phdnews.ir/evidence-only-candidate/",
    open_graph: {
      title: "Open Graph title",
      description: "Open Graph description",
      image_id: "media_asset:hero",
    },
    twitter: {
      title: "Twitter title",
      description: "Twitter description",
      image_id: "media_asset:social",
    },
    structured_data_raw: "{\"@context\":\"https://schema.org\",\"@type\":\"Article\",\"headline\":\"SEO title\"}",
  },
};

const approvedRoute = {
  route: "/article/",
  source_record_id: "article:01e9",
  title: "Route title",
  description: "Route description",
  canonical_url: "https://phdnews.ir/article/",
  canonical_url_candidate: "https://phdnews.ir/unapproved-candidate/",
  robots: "index,follow",
  sitemap_eligible: true,
  news_sitemap_eligible: true,
  metadata_disposition: "complete",
};

function metaValue(descriptor, key, value) {
  return descriptor.meta.find(item => (item.name === key || item.property === key) && item.content === value);
}

test("noindex and sitemap exclusion remain independent of metadata availability", () => {
  const descriptor = buildSeoMetadataDescriptor({
    record,
    route: {
      ...approvedRoute,
      canonical_url: null,
      robots: "noindex,follow",
      sitemap_eligible: true,
      news_sitemap_eligible: true,
      metadata_disposition: "partial",
    },
    site,
  });
  assert.equal(descriptor.indexing.robots, "noindex,follow");
  assert.equal(descriptor.indexing.sitemapEligible, false);
  assert.equal(descriptor.indexing.newsSitemapEligible, false);
  assert.equal(descriptor.canonical.href, null);
  assert.equal(descriptor.canonical.disposition, "omitted_not_approved");
  assert.equal(descriptor.links.some(item => item.rel === "canonical"), false);
  assert.equal(descriptor.meta.some(item => item.property === "og:url"), false);
  assert.ok(metaValue(descriptor, "robots", "max-snippet:-1, max-image-preview:large, max-video-preview:-1, noindex,follow"));
});

test("only approved route canonical URLs are emitted; evidence candidates are ignored", () => {
  const descriptor = buildSeoMetadataDescriptor({ record, route: approvedRoute, site });
  assert.equal(descriptor.canonical.href, approvedRoute.canonical_url);
  assert.equal(descriptor.canonical.disposition, "approved_route_canonical");
  assert.ok(descriptor.links.some(item => item.rel === "canonical" && item.href === approvedRoute.canonical_url));
  assert.equal(descriptor.links.some(item => item.href === approvedRoute.canonical_url_candidate), false);
  assert.equal(metaValue(descriptor, "og:url", "https://phdnews.ir/article/")?.content, "https://phdnews.ir/article/");
});

test("canonical override requires an explicit approval signal and is independent of noindex", () => {
  const unapproved = buildSeoMetadataDescriptor({
    record,
    route: { ...approvedRoute, canonical_url: null },
    site,
    canonicalOverride: "https://phdnews.ir/unreviewed/",
  });
  assert.equal(unapproved.canonical.href, null);
  const approved = buildSeoMetadataDescriptor({
    record,
    route: { ...approvedRoute, canonical_url: null, robots: "noindex,follow" },
    site,
    canonicalOverride: "https://phdnews.ir/approved-override/",
    canonicalOverrideApproved: true,
  });
  assert.equal(approved.canonical.href, "https://phdnews.ir/approved-override/");
  assert.equal(approved.indexing.sitemapEligible, false);
});

test("locale, site metadata, Open Graph and Twitter fields are projected deterministically", () => {
  const descriptor = buildSeoMetadataDescriptor({
    record,
    route: approvedRoute,
    site: { ...site, companyName: "Company name" },
    locale: "fa",
    openGraphLocale: "fa_IR",
    mediaAssets: {
      "media_asset:hero": {
        public_url: "https://cdn.example/hero.jpg",
        alt_text: "Hero alt",
        width: 1200,
        height: 630,
      },
      "media_asset:social": {
        url: "https://cdn.example/social.png",
        alt_text: "Social alt",
        width: 800,
        height: 418,
      },
    },
  });
  assert.equal(descriptor.title, "SEO title");
  assert.deepEqual(descriptor.htmlAttributes, { lang: "fa" });
  assert.ok(metaValue(descriptor, "og:locale", "fa_IR"));
  assert.ok(metaValue(descriptor, "og:site_name", "Company name"));
  assert.ok(metaValue(descriptor, "og:title", "Open Graph title"));
  assert.ok(metaValue(descriptor, "og:description", "Open Graph description"));
  assert.ok(metaValue(descriptor, "twitter:title", "Twitter title"));
  assert.ok(metaValue(descriptor, "twitter:description", "Twitter description"));
  assert.ok(metaValue(descriptor, "twitter:site", "@phdnews_ir"));
  assert.ok(metaValue(descriptor, "og:image", "https://cdn.example/hero.jpg"));
  assert.ok(metaValue(descriptor, "og:image:alt", "Hero alt"));
  assert.ok(metaValue(descriptor, "og:image:width", "1200"));
  assert.ok(metaValue(descriptor, "og:image:height", "630"));
  assert.ok(metaValue(descriptor, "twitter:image", "https://cdn.example/social.png"));
  assert.ok(metaValue(descriptor, "twitter:image:alt", "Social alt"));
  assert.ok(metaValue(descriptor, "twitter:image:width", "800"));
  assert.ok(metaValue(descriptor, "twitter:image:height", "418"));
  assert.ok(metaValue(descriptor, "twitter:label1", "زمان خواندن"));
  assert.ok(metaValue(descriptor, "twitter:data1", "4 دقیقه"));
});

test("legacy reading time and explicit legacy image URLs remain available", () => {
  const legacyRecord = {
    ...record,
    reading_time_minutes: undefined,
    seo: { ...record.seo, open_graph: { title: "Legacy OG title" }, twitter: {} },
    legacy: {
      raw_non_body_projection: {
        seo: {
          rt: 7,
          oi: { su: "https://cdn.example/legacy-og.jpg", at: "Legacy OG alt" },
          ti: { su: "https://cdn.example/legacy-twitter.jpg", at: "Legacy Twitter alt" },
        },
      },
    },
  };
  const descriptor = buildSeoMetadataDescriptor({ record: legacyRecord, route: approvedRoute, site });
  assert.ok(metaValue(descriptor, "og:image", "https://cdn.example/legacy-og.jpg"));
  assert.ok(metaValue(descriptor, "og:image:alt", "Legacy OG alt"));
  assert.ok(metaValue(descriptor, "twitter:image", "https://cdn.example/legacy-twitter.jpg"));
  assert.ok(metaValue(descriptor, "twitter:image:alt", "Legacy Twitter alt"));
  assert.ok(metaValue(descriptor, "twitter:data1", "7 دقیقه"));
  assert.equal(descriptor.images.disposition, "explicit_legacy_asset_url");
});

test("missing canonical image falls back only to the explicit site image; absent fallback omits images", () => {
  const fallback = buildSeoMetadataDescriptor({
    record: { ...record, seo: { ...record.seo, open_graph: {}, twitter: {} } },
    route: approvedRoute,
    site,
  });
  assert.ok(metaValue(fallback, "og:image", site.siteImage));
  assert.ok(metaValue(fallback, "og:image:width", "1024"));
  assert.ok(metaValue(fallback, "og:image:height", "576"));
  assert.equal(fallback.images.disposition, "explicit_site_fallback");

  const omitted = buildSeoMetadataDescriptor({
    record: { ...record, seo: { ...record.seo, open_graph: {}, twitter: {} } },
    route: approvedRoute,
    site: { ...site, siteImage: "" },
  });
  assert.equal(omitted.images.openGraph, null);
  assert.equal(omitted.images.twitter, null);
  assert.equal(omitted.meta.some(item => item.name === "twitter:image"), false);
  assert.equal(omitted.images.disposition, "omitted_missing_asset");
  assert.ok(omitted.warnings.some(value => value.includes("social image omitted")));
});

test("explicit media URL resolver and favicon override are injectable without browser globals", () => {
  const descriptor = buildSeoMetadataDescriptor({
    record,
    route: approvedRoute,
    site: { ...site, siteImage: "" },
    mediaAssets: { "media_asset:hero": { asset_path: "assets/hero.webp", width: 640, height: 360 } },
    resolveAssetUrl: asset => "https://cdn.example/" + asset.asset_path,
    faviconUrl: "https://cdn.example/favicon.png",
  });
  assert.ok(metaValue(descriptor, "og:image", "https://cdn.example/assets/hero.webp"));
  assert.ok(descriptor.links.some(item => item.rel === "icon" && item.href === "https://cdn.example/favicon.png"));
});

test("home, RSS alternates, pagination links and source ordering are preserved", () => {
  const descriptor = buildSeoMetadataDescriptor({
    record,
    route: approvedRoute,
    site,
    feeds: [{ href: "https://phdnews.ir/rss.xml", title: "RSS" }],
    nextPagePath: "/page/2/",
    previousPagePath: "/page/1/",
    extraMeta: [{ name: "custom", content: "custom-value" }],
  });
  assert.equal(descriptor.links[0].rel, "home");
  assert.equal(descriptor.links[0].href, "https://phdnews.ir/");
  assert.equal(descriptor.links[1].rel, "icon");
  assert.ok(descriptor.links.some(item => item.rel === "alternate" && item.href === "https://phdnews.ir/rss.xml"));
  assert.ok(descriptor.links.some(item => item.rel === "next" && item.href === "https://phdnews.ir/page/2/"));
  assert.ok(descriptor.links.some(item => item.rel === "prev" && item.href === "https://phdnews.ir/page/1/"));
  assert.ok(metaValue(descriptor, "custom", "custom-value"));
  assert.ok(descriptor.links[1].href.startsWith("data:image/png;base64,"));
});

test("structured data parses from the canonical record and falls back to the pinned route projection", () => {
  const parsed = buildSeoMetadataDescriptor({ record, route: approvedRoute, site });
  assert.equal(parsed.structuredDataStatus, "parsed_record_json");
  assert.equal(parsed.structuredData.value["@type"], "Article");

  const routeFallback = buildSeoMetadataDescriptor({
    record: { ...record, seo: { ...record.seo, structured_data_raw: "{invalid" } },
    route: { ...approvedRoute, structured_data: { "@context": "https://schema.org", "@type": "WebPage" } },
    site,
  });
  assert.equal(routeFallback.structuredDataStatus, "route_projection_fallback");
  assert.equal(routeFallback.structuredData.value["@type"], "WebPage");

  const invalid = buildSeoMetadataDescriptor({
    record: { ...record, seo: { ...record.seo, structured_data_raw: "{invalid" } },
    route: { ...approvedRoute, structured_data: null },
    site,
  });
  assert.equal(invalid.structuredData, null);
  assert.equal(invalid.structuredDataStatus, "invalid_record_json_omitted");

  const disabled = buildSeoMetadataDescriptor({ record, route: approvedRoute, site, noSchema: true });
  assert.equal(disabled.structuredData, null);
  assert.equal(disabled.structuredDataStatus, "disabled");
});

test("route and record identities must agree, including inherited shared landing metadata", () => {
  assert.throws(
    () => buildSeoMetadataDescriptor({
      record: { ...record, id: "article:other" },
      route: { ...approvedRoute, metadata_inheritance: { source_record_id: "article:01e9" } },
      site,
    }),
    /route expects article:01e9/,
  );
});

test("missing route disposition fails closed to noindex and unavailable metadata", () => {
  const descriptor = buildSeoMetadataDescriptor({ record: {}, route: {}, site: {} });
  assert.equal(descriptor.indexing.robots, "noindex,follow");
  assert.equal(descriptor.indexing.sitemapEligible, false);
  assert.equal(descriptor.indexing.metadataDisposition, "unavailable");
  assert.equal(descriptor.canonical.href, null);
  assert.equal(descriptor.structuredDataStatus, "unavailable");
});
