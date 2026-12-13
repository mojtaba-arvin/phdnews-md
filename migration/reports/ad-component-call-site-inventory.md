# Advertising component call-site and placement inventory

- Legacy source pin: `p1458/phdnews@1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Public Build pin: `p1458/phdnews@31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Evidence: exact source file/blob inventory and pinned-ref code-search matches, then local inspection of matched call sites.
- Status: static source call-site pass; not browser/runtime observation. Line numbers refer to the pinned source commit.

## Component call sites

| Component | Active call sites | Conditional/wrapper behavior and evidence |
|---|---|---|
| Ad1 | `topics-widget.js:36`; `templates/index.js:858` | In TopicsWidget, grouped inside AdContainer titled “محبوبت ترین آگهی های دکتری تخصصی” with Ad3. On home page, wrapped by AdContainer titled “آگهی مرتبط با مصاحبه دکتری ۱۴۰۱ و ۱۴۰۲”. `post-entry.js:408` occurrence is commented out. |
| Ad2 | `content-footer.js:91`; `news-widget.js:24`; `post-entry.js:374`; `templates/index.js:697` | All active uses are wrapped by AdContainer. ContentFooter and NewsWidget set `toShowOnSidebar`; PostEntry also sets it. Index wraps it in an AdContainer titled “ریپرتاژ آگهی ثبت نام کنفرانس برای چاپ مقاله”. |
| Ad3 | `topics-widget.js:30`; `templates/index.js:1058` | TopicsWidget groups it with Ad1 under a title saying “محبوبت ترین آگهی های دکتری تخصصی”. Index wraps it in an AdContainer titled “آگهی مرتبط با تقویت رزومه دکتری ۱۴۰۱ و ۱۴۰۲”. The PostEntry occurrence at line 362 is commented out. |
| Ad4 | `content-footer.js:112` | Rendered below the “انتقادات و پیشنهادات” widget title in the left sidebar; no explicit wrapper or props at call site. |
| Ad5 | `templates/index.js:1080`; `templates/topics-archive.js:195` | Rendered in an AutoRow. Topics archive renders it only when `pageNumber === 1`; home page passes full-width spacing classes. |
| Ad6 | `content-footer.js:98`; `post-entry.js:378`; `term-index.js:490`; `term-replies.js:73`; `term-topics.js:75`; `templates/shared.js:193`; `templates/status.js:65`; `templates/topics-archive.js:131` | ContentFooter renders it only when `noTopicsAd` is false. Topics archive renders it only when `pageNumber !== 1`. Several other pages use it as the right sidebar. The occurrence at `term-index.js:374` is commented out. |
| Ad7 | `templates/index.js:1134` | Rendered in an AutoRow after the home-page content section; no currentPath prop. |
| Ad8 | `post-entry.js:598`; `templates/index.js:628`; `templates/topics-archive.js:153` | Rendered in an AutoRow. Topics archive supplies `isLeftLogo`; PostEntry and index supply container classes. |
| Ad9 | `templates/index.js:846`; `templates/topics-archive.js:128` | Right-sidebar navigation block; both call sites pass `currentPath`. |
| Ad10 | `templates/index.js:847`; `templates/topics-archive.js:129` | Paired with Ad9 in the right sidebar; index adds margin classes. Both pass `currentPath`. |
| Ad11 | `post-entry.js:376`; `post-entry.js:519` | Two active PostEntry uses: one inside the conference promotion AdContainer, another in the post footer after Ad12. The Index occurrence at line 265 is commented out. |
| Ad12 | `post-entry.js:518`; `templates/index.js:737` | In post footer and home page. Index supplies postfix “راه اندازی شد”. |
| Ad13 | None confirmed active | Only occurrence found is commented out in `templates/index.js:780`; do not model it as an active placement without additional runtime evidence. |
| Ad14 | `post-entry.js:343`; `term-index.js:388` | Rendered above main content inside RelativeContainer/AutoRow with responsive width classes. |

## Source files and immutable provenance

| Source file | Git blob SHA-1 |
|---|---|
| `gatsby-site/src/components/top-nav.js` | `7691a24412bba153fac680353c2eb9f8c67bfea6` |
| `gatsby-site/src/components/footer.js` | `6ebee31a3d308c276115041c226fda30984fcf4d` |
| `gatsby-site/src/components/content-footer.js` | `f9e50cdc64db7ebeb3b5f911052dc8962d2edc27` |
| `gatsby-site/src/components/news-widget.js` | `cf2e2958ed54eb0494e806279234f57585c8b6f4` |
| `gatsby-site/src/components/post-entry.js` | `2a951eae36bde1fb33c568ef11bb8b2cf9845b27` |
| `gatsby-site/src/components/term-index.js` | `53cefa58c0595c40ee1472d3da6a922f0287160e` |
| `gatsby-site/src/components/topics-widget.js` | `5e170401099c86ae3bf4680714fcc176f6f4c246` |
| `gatsby-site/src/components/term-replies.js` | `75de1de90fa4f3dcc9dd11c38576a1aa3f6f073e` |
| `gatsby-site/src/components/term-topics.js` | `bc1889904ee5dc6939cc32c4e4ae6119b3d7ffc7` |
| `gatsby-site/src/templates/index.js` | `0f46c3fe483d8bced998aecbe22f1b09f34fb782` |
| `gatsby-site/src/templates/shared.js` | `65aba473b56f4391a89e0fc7e799e3f6c69eda65` |
| `gatsby-site/src/templates/status.js` | `68a236a3c272c04597ed83e047f0b1415dae0b16` |
| `gatsby-site/src/templates/topics-archive.js` | `7f5016b6072130244d9cc57d12939e9c7cadc54f` |

## Navigation evidence surfaced during call-site traversal

- TopNav has six active menu entries: Postdoctoral research, PhD test news, PhD without-exam news, PhD interview news, discussion topics, and academic aptitude resources. Three candidate entries in the same block (English language test, research-based PhD, tuition) are commented out and must not be emitted as active menu links.
- TopNav social links are LinkedIn and Instagram. It also has conditional refresh/back controls, a menu toggle, a share/options toggle, and a one-second poll of Gatsby's `data-update-available` marker.
- Footer is not a simple list: it contains responsive content columns, multiple native `details/summary` disclosures, nested in-page links, external social links, a PWA help panel, and a subscription modal. The full Footer link tree remains to be extracted.
- `nav-item.js` behavior remains the canonical rule source for active-path comparison, in-page anchors, scroll-to-top behavior, and icon class rendering.

## Remaining verification

- Traverse all nested component imports and all dynamic/conditional placement paths; this inventory covers direct JSX call sites found for Ad1–Ad14.
- Resolve Ad13's inactive/commented placement and Ad4/Ad14 visibility at runtime.
- Capture prop values and parent layout conditions at every active call site, then reconcile them against the public Build route families.
- Resolve asset hashes for every image/video used by the active placements.
- Browser/runtime observation, viewport screenshots, impressions/click tracking and consent behavior remain unverified.
