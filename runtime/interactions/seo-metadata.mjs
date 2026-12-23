const DEFAULT_FAVICON = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAMAAABEpIrGAAAAt1BMVEUeKlr6+vpnb4+xtcWZnrRaYoaLkqrGydQ7RW8kMF8gLFursMJeZok/SXL///+WnLKCiaNVXoNETnYzPmouOWYpNWL29vjk5eucobeGjKZ8g6Bwd5YxPGjn6e3h4+jCxdG+wc+Jj6l0fJliaoxMVXxIUnk4Q23v8PTZ2+LT1d/Q0tutscOorL+lqbySmK9rc5Ls7fHc3uTJzNe4u8ueo7iRl66OlKxbZIf8/Pzs7fDd3+WdorZQWn8Izdn7AAABM0lEQVQ4y9XSx27DMAyAYbK1bEveu7bjPbL36nr/52pUFEqaBD31kv8m6AN5ITxOzHm6yWEgogXeqaAC1Hi3WgALcR5X0xC7in+UcTXPEdESQEIkXkOXqNocyPTJDUpE6RfQ0R6gSrxgjrKPoa5eg25mEFM1RsQwD76JH/B2Baib5qgmKA/4BNyz8GbFKdX+AaPewT8AC8DJL0GMOJlwoIzwXcF1qUT8FQvgZXinzANRbz3fZPXwjzWWB2QJyW6XLhv4lCGw/ONMcgV4edVA1kApbN1WYGb2ZOjhYtGegYYtB1OidiGNNulhO8CYwhlI0oSDSEnZMM0SrUigicbqBQhW4xPYA8B2MzXWQ5cyOl5cAKjN7wkVJGYN2Yo5eRkeBTAMYMSFVtdd8EkAXcvP2ICH6QsJLRjTeucnLAAAAABJRU5ErkJggg==";
const ROBOTS_PREFIX = "max-snippet:-1, max-image-preview:large, max-video-preview:-1, ";

function text(value) {
  return typeof value === "string" && value.trim() ? value : null;
}

function positiveInteger(value) {
  return Number.isInteger(value) && value > 0 ? value : null;
}

function appendPath(siteUrl, path) {
  const base = text(siteUrl);
  const relative = text(path);
  if (!base || !relative) return null;
  return base.replace(/\/+$/, "") + "/" + relative.replace(/^\/+/, "");
}

function safeDecode(value) {
  try {
    return decodeURIComponent(value);
  } catch {
    return value;
  }
}

function resolveMediaImage(id, mediaAssets, resolveAssetUrl) {
  if (!text(id) || !mediaAssets || typeof mediaAssets !== "object") return null;
  const asset = mediaAssets[id];
  if (!asset || typeof asset !== "object") return null;
  let url = text(asset.public_url) || text(asset.url);
  if (!url && typeof resolveAssetUrl === "function") {
    url = text(resolveAssetUrl(asset, id));
  }
  if (!url) return null;
  return {
    url,
    alt: text(asset.alt_text) || text(asset.caption),
    width: positiveInteger(asset.width),
    height: positiveInteger(asset.height),
    source: id,
  };
}

function explicitImageUrl(value) {
  const url = text(value);
  return url && (/^https?:\/\//i.test(url) || (url.startsWith("/") && !url.startsWith("//"))) ? url : null;
}

function resolveImagePair({ seo, record, site, mediaAssets, resolveAssetUrl }) {
  const legacySeo = record.legacy?.raw_non_body_projection?.seo || {};
  const ogAsset = resolveMediaImage(seo.open_graph?.image_id, mediaAssets, resolveAssetUrl)
    || (explicitImageUrl(legacySeo.oi?.su) ? {
      url: explicitImageUrl(legacySeo.oi.su),
      alt: text(legacySeo.oi?.at),
      width: 640,
      height: 360,
      source: "legacy_explicit_url",
    } : null);
  const twitterAsset = resolveMediaImage(seo.twitter?.image_id, mediaAssets, resolveAssetUrl)
    || (explicitImageUrl(legacySeo.ti?.su) ? {
      url: explicitImageUrl(legacySeo.ti.su),
      alt: text(legacySeo.ti?.at),
      width: 640,
      height: 360,
      source: "legacy_explicit_url",
    } : null);
  const siteFallback = text(site.siteImage)
    ? {
        url: text(site.siteImage),
        alt: text(site.siteName),
        width: 1024,
        height: 576,
        source: "site_fallback",
      }
    : null;
  const og = ogAsset || siteFallback;
  const twitter = twitterAsset || og;
  const fallbackUsed = !ogAsset && Boolean(siteFallback);
  return {
    openGraph: og ? {
      ...og,
      alt: og.alt || text(seo.open_graph?.title) || text(seo.title) || text(record.title),
      width: og.width || (fallbackUsed ? 1024 : 640),
      height: og.height || (fallbackUsed ? 576 : 360),
    } : null,
    twitter: twitter ? {
      ...twitter,
      alt: twitter.alt || og?.alt || text(seo.twitter?.title) || text(seo.open_graph?.title) || text(record.title),
      width: twitter.width || (twitter.source === "site_fallback" ? 1024 : 640),
      height: twitter.height || (twitter.source === "site_fallback" ? 576 : 360),
    } : null,
    disposition: ogAsset?.source === "legacy_explicit_url" ? "explicit_legacy_asset_url"
      : ogAsset ? "canonical_media_asset" : siteFallback ? "explicit_site_fallback" : "omitted_missing_asset",
  };
}

function structuredDataDescriptor({ raw, routeValue, noSchema }) {
  if (noSchema) return { value: null, status: "disabled" };
  if (raw && typeof raw === "object") return { value: raw, status: "record_object" };
  if (typeof raw === "string" && raw.trim()) {
    try {
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === "object") {
        return { value: parsed, status: "parsed_record_json" };
      }
    } catch {
      // The pinned route projection is an independently retained fallback.
    }
  }
  if (routeValue && typeof routeValue === "object") {
    return { value: routeValue, status: "route_projection_fallback" };
  }
  if (typeof raw === "string" && raw.trim()) {
    return { value: null, status: "invalid_record_json_omitted" };
  }
  return { value: null, status: "unavailable" };
}

/**
 * Build a deterministic, renderer-neutral SEO descriptor from one canonical
 * record and its generated route disposition. Only route.canonical_url is an
 * approved canonical target; canonical_url_candidate is intentionally ignored.
 */
export function buildSeoMetadataDescriptor({
  record = {},
  route = {},
  site = {},
  mediaAssets = {},
  resolveAssetUrl,
  feeds = [],
  extraMeta = [],
  canonicalOverride,
  canonicalOverrideApproved = false,
  noSchema = false,
  noIndex = false,
  nextPagePath,
  previousPagePath,
  faviconUrl,
  locale = "fa",
  openGraphLocale = "fa_IR",
} = {}) {
  if (!record || typeof record !== "object" || !route || typeof route !== "object") {
    throw new TypeError("record and route must be objects");
  }
  const expectedRecordId = text(route.metadata_inheritance?.source_record_id)
    || text(route.source_record_id);
  if (expectedRecordId && expectedRecordId !== text(record.id)) {
    throw new TypeError("route expects " + expectedRecordId + ", received " + (text(record.id) || "an unidentified record"));
  }

  const seo = record.seo && typeof record.seo === "object" ? record.seo : {};
  const siteUrl = text(site.siteUrl);
  const siteName = text(site.siteName);
  const title = text(seo.title) || text(route.title) || text(record.title);
  const description = text(seo.meta_description)
    || text(seo.open_graph?.description)
    || text(route.description);
  const openGraphTitle = text(seo.open_graph?.title) || title;
  const twitterTitle = text(seo.twitter?.title) || openGraphTitle || title;
  const openGraphDescription = text(seo.open_graph?.description) || description;
  const twitterDescription = text(seo.twitter?.description) || openGraphDescription || description;

  const routeRobots = text(route.robots) || "noindex,follow";
  const routeNoIndex = noIndex || routeRobots.split(",").some(value => value.trim().toLowerCase() === "noindex");
  const routeNoFollow = routeRobots.split(",").some(value => value.trim().toLowerCase() === "nofollow");
  const robots = (routeNoIndex ? "noindex" : "index") + "," + (routeNoFollow ? "nofollow" : "follow");
  const canonicalHref = (canonicalOverrideApproved ? text(canonicalOverride) : null) || text(route.canonical_url);
  const canonicalApproved = Boolean(canonicalHref);
  const imagePair = resolveImagePair({ seo, record, site, mediaAssets, resolveAssetUrl });

  const meta = [];
  if (description) meta.push({ name: "description", content: description });
  meta.push({ name: "robots", content: ROBOTS_PREFIX + robots });
  if (canonicalHref) meta.push({ property: "og:url", content: safeDecode(canonicalHref) });
  meta.push({ property: "og:locale", content: openGraphLocale });
  meta.push({ property: "og:type", content: "website" });
  if (siteName) meta.push({ property: "og:site_name", content: text(site.companyName) || siteName });
  if (openGraphTitle) meta.push({ property: "og:title", content: openGraphTitle });
  if (text(site.instagram)) meta.push({ property: "og:see_also", content: text(site.instagram) });
  if (text(site.twitterSite)) meta.push({ property: "og:see_also", content: "https://twitter.com/" + text(site.twitterSite) });

  meta.push({ name: "twitter:card", content: "summary" });
  if (text(site.domain)) meta.push({ name: "twitter:domain", content: text(site.domain) });
  if (text(site.twitterSite)) meta.push({ name: "twitter:site", content: "@" + text(site.twitterSite) });
  if (twitterTitle) meta.push({ name: "twitter:title", content: twitterTitle });
  if (openGraphDescription) meta.push({ property: "og:description", content: openGraphDescription });
  if (twitterDescription) meta.push({ name: "twitter:description", content: twitterDescription });

  if (imagePair.openGraph) {
    const image = imagePair.openGraph;
    meta.push(
      { property: "og:image", content: image.url },
      { property: "og:image:alt", content: image.alt || openGraphTitle || title || "" },
      { name: "og:image:width", content: String(image.width) },
      { name: "og:image:height", content: String(image.height) },
    );
  }
  if (imagePair.twitter) {
    const image = imagePair.twitter;
    meta.push(
      { name: "twitter:image", content: image.url },
      { name: "twitter:image:alt", content: image.alt || twitterTitle || title || "" },
      { name: "twitter:image:width", content: String(image.width) },
      { name: "twitter:image:height", content: String(image.height) },
    );
  }

  const readingTime = positiveInteger(record.reading_time_minutes)
    || positiveInteger(record.legacy?.raw_non_body_projection?.seo?.rt);
  if (readingTime) {
    meta.push(
      { name: "twitter:label1", content: "زمان خواندن" },
      { name: "twitter:data1", content: readingTime + " دقیقه" },
    );
  }

  for (const item of Array.isArray(extraMeta) ? extraMeta : []) {
    if (item && typeof item === "object" && text(item.name || item.property) && text(item.content)) {
      meta.push({ ...item });
    }
  }

  const links = [];
  const homeHref = appendPath(siteUrl, "/");
  if (homeHref) links.push({ rel: "home", href: homeHref });
  const icon = text(faviconUrl) || DEFAULT_FAVICON;
  links.push({ rel: "icon", type: "image/png", href: icon });

  for (const feed of Array.isArray(feeds) ? feeds : []) {
    if (!feed || typeof feed !== "object" || !text(feed.href)) continue;
    links.push({ rel: "alternate", content: "application/rss+xml", ...feed });
  }

  if (canonicalApproved) {
    links.push(
      { rel: "canonical", href: canonicalHref },
      { rel: "alternate", hreflang: "fa-IR", href: canonicalHref },
      { rel: "alternate", hreflang: "x-default", href: canonicalHref },
    );
  }
  const nextHref = appendPath(siteUrl, nextPagePath);
  const previousHref = appendPath(siteUrl, previousPagePath);
  if (nextHref) links.push({ rel: "next", href: nextHref });
  if (previousHref) links.push({ rel: "prev", href: previousHref });

  const structured = structuredDataDescriptor({
    raw: seo.structured_data_raw,
    routeValue: route.structured_data,
    noSchema,
  });

  return {
    title,
    htmlAttributes: { lang: locale },
    meta,
    links,
    structuredData: structured.value ? { type: "application/ld+json", value: structured.value } : null,
    structuredDataStatus: structured.status,
    indexing: {
      robots,
      sitemapEligible: !routeNoIndex && route.sitemap_eligible === true,
      newsSitemapEligible: !routeNoIndex && route.news_sitemap_eligible === true,
      metadataDisposition: text(route.metadata_disposition) || "unavailable",
    },
    canonical: {
      href: canonicalApproved ? canonicalHref : null,
      disposition: canonicalApproved ? "approved_route_canonical" : "omitted_not_approved",
    },
    images: {
      openGraph: imagePair.openGraph,
      twitter: imagePair.twitter,
      disposition: imagePair.disposition,
    },
    warnings: [
      ...(imagePair.disposition === "omitted_missing_asset" ? ["social image omitted: no explicit media URL or site fallback"] : []),
      ...(structured.status === "invalid_record_json_omitted" ? ["record structured_data_raw is invalid JSON and no route projection is available"] : []),
    ],
  };
}
