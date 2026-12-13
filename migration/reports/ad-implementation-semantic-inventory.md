# Gatsby advertising component semantic inventory

- Source pin: `p1458/phdnews@1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Scope: all 14 files under `gatsby-site/src/components/ad/`
- Evidence method: pinned source tree blob IDs plus source inspection; this is static source evidence, not browser/runtime observation.
- Values such as hardcoded copy, destinations and media references are retained here as migration evidence. Do not treat these components as a normalized ad-serving system: the inspected implementations include editorial/promotional CTAs and navigation blocks as well as sponsored-looking content.

| Component | Source blob | Approx. lines | Semantic role / source evidence | Behavior and dependencies |
|---|---|---:|---|---|
| Ad1 | `df46145ad1a3a409e300515c5bf6a9eb05abce3f` | 104 | Expert/sponsored article card; author “دکتر رضایی افشار”, role “داور ثبت اختراعات”; article `/shared/7d13/مشاوره-ثبت-اختراع-برای-مصاحبه-دکتری/`; avatar and responsive article image. | Uses Avatar, Picture, Link and SharpNavigate; current-route comparison suppresses the link/card navigation when already on target; sidebar/container class variants. |
| Ad2 | `115308dd902e41ee83ca00340502be8fba1ec397` | 86 | Conference promotion for ICEET; article `/shared/3cc0/نداشتن-مقاله-در-مصاحبه-دکتری/`; hardcoded event date “1 تیر 1401”. | Gatsby Link and SharpNavigate; route-aware suppression; sidebar changes title sizing, date visibility and minimum height. |
| Ad3 | `e7ee8141a1ea1851c939cc9ca89f4ecac95dcd85` | 104 | Publisher/book-consulting promotion; publisher “انتشارات پادمیرا”; article `/shared/cf56/امتیاز-ترجمه-کتاب-در-مصاحبه-دکتری/`; embedded MP4 media. | Avatar, Gatsby Link, SharpNavigate; explicit media URL and background color; route-aware behavior and responsive classes. |
| Ad4 | `9c96404edc29eb9d3816dd857a6ae521a9fdf03c` | 43 | Social CTA inviting discussion on Twitter using `#پی_اچ_دی_نیوز`. | Reads `twitterSite` from site metadata and constructs the Twitter profile URL; external anchor and icon. |
| Ad5 | `da049e0934a2644c277399e9ffcbe40c2bd5cbc2` | 166 | Long-form “تبادل نظر دکتری” participation guide; image and three channel sections: Instagram, Twitter and LinkedIn. | Static copy and external links; responsive visibility classes; includes commented-out legacy copy/icons which should be retained as source evidence, not assumed active UI. |
| Ad6 | `31eb834bca95b14f41f882e38ac7a1c8939f739b` | 85 | Create-a-discussion CTA linking to `/topics/`; prompts “سوالی درباره مصاحبه دکتری دارید؟”. | Avatar/Picture and Gatsby Link; responsive sidebar hides one visual variant at 1300px; destination is a route, not a paid campaign URL. |
| Ad7 | `28dc4fe77b848c4f736f9b21e7744316195f57d6` | 47 | “چرا پی اچ دی نیوز” / brand-explanation panel with `why-phdnews` image. | Static image/copy and iconography; no dynamic routing logic identified in inspected source. |
| Ad8 | `c2b0f7469696847296ed8b64c71efb113edb4cdc` | 139 | Twitter hashtag campaign / discussion instructions for `#پی_اچ_دی_نیوز`; links to hashtag and account `@phdnews_ir`. | External links; responsive content/column behavior; multiple embedded Gatsby links to related topic pages. |
| Ad9 | `67bf9577779474e32208c3c54c917df1cae65f27` | 78 | Related-news navigation block “اخبار نتایج دکتری ۱۴۰۱”; five hardcoded hashtag destinations. | Maps a local navList; omits the current route after decoding `currentPath`; Gatsby Link; semantic navigation, not an ad placement. |
| Ad10 | `38cc5e542ed609c42a686b7a28ac08a9de6519ee` | 98 | Related-news navigation block “اخبار انتخاب رشته دکتری ۱۴۰۱”; five active hardcoded hashtag destinations, including icon metadata on two items. | Current-route exclusion; Gatsby Link; responsive classes; commented-out candidate items are not active destinations. |
| Ad11 | `7b50ab115a4957bf03d66e69e94ec980cb3bdd59` | 69 | Related-news navigation block “اختصاصی کنکور دکتری ۱۴۰۲ - ۱۴۰۳”; three hardcoded article destinations. | Current-route exclusion; Gatsby Link; optional icon rendering; container class can be supplied. |
| Ad12 | `106de09cc4be46212006919173a49ccb964069c7` | 51 | Instagram follow CTA for `@PhdNews.ir`; copy describes doctoral-exam news and communication. | External Instagram link; optional `postfix` changes the CTA suffix; container class. |
| Ad13 | `901a81ac56768f88d22b59324bd2ed7b86fd24ca` | 52 | Social-network engagement promotion (“وقت کافی برای چک کردن شبکه های اجتماعی ندارید؟”). | Responsive sidebar/title variants and CTA overlay; inspected excerpt does not establish its complete target destination, so destination remains unresolved pending full-source field extraction. |
| Ad14 | `552464ccd1a748dbbaf127d6706f36137976ab58` | 138 | FAQ/contact accordion: “من سوال دارم کجا بپرسم؟”; links to doctoral admission topics and directs users to Instagram comments/DM. | Native `details/summary` disclosure behavior; PrimaryCol; external Instagram links; second disclosure section with example message and responsive text. |

## Important modeling distinctions

1. These 14 files are not 14 equivalent commercial ad records. The set mixes sponsored/editorial promotions (Ad1–Ad3), social engagement CTAs (Ad4–Ad8, Ad12–Ad13), related-content navigation (Ad9–Ad11), and help/FAQ interaction (Ad14).
2. Preserve each component as a distinct source implementation and map it to a typed presentation component. Only create advertiser/campaign/creative/placement entities where source evidence supports those concepts.
3. Hardcoded titles, dates, author/publisher labels, article paths, hashtag destinations, social handles, image/video URLs, icon classes and responsive classes are source data. They must not be discarded as “presentation-only”.
4. Route-aware exclusions in Ad1–Ad3 and Ad9–Ad11 are behavioral rules. Preserve decoded path comparison and current-item suppression explicitly.
5. The inspected files establish static component behavior and responsive class usage, but not actual placement frequency, page targeting, runtime visibility, ad rotation, impression tracking, click tracking, consent behavior or campaign scheduling. These require component call-site traversal and runtime evidence.
6. Source-level names under `components/ad` are legacy naming, not a reliable taxonomy. Target classification must follow observed semantics rather than file names.

## Remaining verification

- Extract complete prop signatures and every component call site to determine actual placement contexts and per-call overrides.
- Resolve Ad13's complete CTA target and all destination values from full source.
- Resolve all image/video references to the asset inventory and record content hashes.
- Capture all active and commented-out links separately; only active UI should populate canonical navigation.
- Observe responsive and disclosure states in a running legacy build; source classes alone do not prove rendered visibility.
- Reconcile these component definitions against public Build output and page routes.
