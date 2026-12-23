# Renderer-neutral interaction adapters

These modules preserve source-observed interaction contracts without tying the
canonical content repository to React, Gatsby, or a specific UI framework.

## Discussion and replies

- Import buildCommentRequest to construct the exact request envelope.
- Use createCommentFetchTransport(commentApi) with the configured comment API URL.
- Use createDiscussionSubmissionController({ transport, onSubmit }) to manage
  sending, application errors, network errors, editor preservation, and success.
- The request uses the source-observed p, t, optional c, and optional t0 fields.
  The default post key is 964e; text length is 1–280 JavaScript characters and
  is not trimmed.
- No automatic retry is performed. The remote worker's idempotency and
  persistence behavior are not verified; a manual retry after an ambiguous
  timeout may create a duplicate.

Example integration:

    import {
      createCommentFetchTransport,
      createDiscussionSubmissionController
    } from "./discussion-form.mjs";

    const controller = createDiscussionSubmissionController({
      transport: createCommentFetchTransport(commentApi),
      onSubmit: (text, parentKey) => refreshDiscussion(text, parentKey)
    });

    const result = await controller.submit({
      postKey: post?.pk,
      text: editorValue,
      parentKey: parentPermalinkKey,
      defaultTagName
    });
    const state = controller.getState();

## Email subscription

- buildSubscriptionFormDescriptor({ actionUrl, email }) returns the
  source-observed native POST form descriptor: target _blank, one required
  email field, and the configured Follow.it action URL.
- createSubscriptionModalController() provides deterministic open/close/toggle
  state for a UI adapter.
- The builder does not call Follow.it, submit the form, or claim delivery,
  confirmation, duplicate handling, or provider availability. Render the
  descriptor as a native form so browser email validation and the provider's
  own confirmation flow remain in control.

## Verification boundary

tests/js/discussion-subscription.test.mjs is executed by
tests/test_discussion_subscription_runtime.py as part of the repository test
suite. These tests exercise local adapters and injected transports only; they
do not contact the Cloudflare Worker or Follow.it.

## Navigation runtime adapter

`navigation.mjs` preserves the six active top-navigation items and all 18 footer `NavItem` call sites from the source inventory. It models independent menu/options state, outside-click closure, home/back/update controls, same-path anchor and scroll-to-top behavior, cross-route navigation state, active-path matching, and the decoded share URL. The controller receives navigation, scroll, and reload callbacks so the core behavior is testable without Gatsby, browser globals, Cloudflare, or provider credentials. Static adapter tests do not claim a production browser or responsive-visibility verification.

## WebP and responsive image selection

- `detectWebpSupport({ document })` checks the browser's WebP canvas data URL and fails closed when canvas support is unavailable or throws.
- `applyWebpSupportClass({ document })` adds `no-webp-supported` to the document body when WebP is unavailable and removes it when support is present. Both the document and detector are injectable for host integration and tests.
- `selectImageSource({ webpSrc, jpgSrc, webpSupported })` selects WebP only when supported and a non-empty WebP URL exists; otherwise it returns the JPEG fallback.
- `selectPostImageSource(...)` uses the square 640×640 rendition at viewport widths up to and including 460px, and the horizontal 640×360 rendition above that breakpoint. A post without a horizontal rendition remains unavailable, matching the source contract.
- The selected WebP source is explicitly typed as `image/webp`; this corrects the legacy `Picture` source element's recorded `image/jpeg` MIME mismatch.

The Node tests run through `tests/test_image_format_runtime.py` in the repository's normal Python test suite. They verify feature detection, failure behavior, the no-WebP body class, format fallback, and the 460px responsive boundary. They are deterministic adapter tests, not a claim of real-device browser acceptance.


## Table of contents, heading observation and scrolling

- \`buildHeadingTree(records)\` reconstructs the source's nested H2/H3 list from heading records carrying \`id\`, \`text\`, and \`level\` or \`tagName\`. \`flattenHeadingTree\` appends source-specific extra entries (for example the discussion/quote entry) at the root.
- \`createTableOfContentsController()\` starts collapsed and exposes deterministic expanded/toggle state; \`isTableOfContentsActivationKey\` recognizes only Enter and Space for keyboard activation. A host renderer should use a native button or an equivalently focusable control.
- \`observeHeadings\` observes \`[id^="id-"]\` with the source \`90px 0% -80% 0%\` root margin, selects the first intersecting entry, and disconnects on cleanup.
- \`getIdOffset\` preserves page-scroll, client-border, \`scroll-margin-top\`/legacy \`scroll-snap-margin-top\`, and optional offset calculations. Missing headings and invalid style values fail safely.
- \`scrollToSection\` preserves hash-driven smooth scrolling and opening of \`details\` elements, plus the source \`sts\` state-navigation path with a 62px header offset.
- \`navigateToHeading\` preserves the source SharpNavigate distinction: navigate when the selected hash differs, otherwise open details and smoothly reposition the current heading.

These are dependency-injected browser adapters. Node tests use deterministic DOM/observer fakes; they do not claim live browser or assistive-technology acceptance.


## Responsive image rendering descriptors

- `buildPictureDescriptor` maps the generic source `Picture` component: WebP/JPEG selection, the `(max-width: 1220px)` source entry, optional background color and CSS classes, explicit alt text, 640×360 defaults, and eager/lazy loading. Both descriptors default to the source components' initial `webpSupported=true` state; the host should pass the resolved feature-detection result when available.
- `buildPostPictureDescriptor` maps `PostPicture`: horizontal rendition as the `img` fallback, optional 640×640 square source at `(max-width: 460px)`, `post.it.alt || post.title`, `post.it.bc`, lazy loading, and the source 640×360 dimensions.
- Horizontal and square renditions are selected independently. A missing horizontal WebP falls back to JPEG even when a square WebP exists; a post with no horizontal rendition remains unavailable.
- The emitted MIME type follows the selected format. This avoids the legacy generic `Picture` component's recorded WebP-as-JPEG source MIME mismatch.

The descriptors are renderer-neutral. The host must render each descriptor as a native `picture` with its `sources` followed by the `img`. Node tests validate descriptor behavior, not actual browser media-query selection or visual layout.


## Responsive layout and typography descriptors

`buildResponsiveLayoutDescriptor` accepts a viewport width, parsed canonical responsive-contract records, and parsed design-token records. It returns active width-query rules, documented behavior, unsupported active queries, matched breakpoint IDs, CSS-variable mappings, and token conflicts.

Width thresholds are inclusive. Commented-out/inactive rules are excluded. Unsupported active media queries are surfaced in `unresolvedRules` rather than silently ignored. The descriptor is renderer-neutral: the host applies the returned source rules and CSS variables; this module does not apply styles or claim browser/device visual acceptance.


## SEO metadata projection

- `buildSeoMetadataDescriptor({ record, route, site, mediaAssets, ... })` produces ordered, renderer-neutral title, meta, link, robots, canonical, social-image, and JSON-LD descriptors from one canonical record and its exact generated route disposition.
- The route's approved `canonical_url` is the only default canonical source. Evidence-only `canonical_url_candidate` and record SEO candidates are never promoted; an explicit host override requires `canonicalOverrideApproved=true`.
- Route robots state controls indexing independently of metadata availability. Missing route state fails closed to noindex, and sitemap eligibility cannot override noindex.
- Images require an explicit canonical media URL, a retained source URL, or the configured site-image fallback. The adapter never guesses a CDN URL from a repository path.
- Invalid structured data is replaced only by a valid pinned route projection; otherwise it is omitted with a status/warning. `noSchema` disables JSON-LD.

See [the SEO metadata runtime contract](../../docs/phdnews/seo-metadata-runtime-contract.md). The Python unittest wrapper executes the Node tests in `tests/js/seo-metadata.test.mjs`; this proves descriptor behavior, not browser rendering or live search indexing.

## Consent-gated analytics plan

- `SOURCE_ANALYTICS_CONFIG` is an immutable transcription of the pinned Clarity and Google Analytics identifiers/options, source resource hints, CSP directives, and source/build provenance.
- `buildAnalyticsLoadPlan` returns provider adapters and provider-specific resource hints/CSP additions only when the host supplies explicit analytics consent, an explicit hosted/production mode, and an adapter. Local/self-hosted mode is disabled by default.
- Do Not Track suppresses both providers. Google Analytics DNT behavior is source-confirmed; Clarity suppression is a conservative local policy and is not represented as source behavior.
- The module has no browser globals, provider SDK imports, script insertion, network, cookies, or storage. It does not implement a consent UI or contact either provider.

See [the analytics consent runtime contract](../../docs/phdnews/analytics-consent-runtime-contract.md). The Python unittest wrapper executes the Node tests in `tests/js/analytics-consent.test.mjs`.
