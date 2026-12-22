# Static navigation, footer and interaction inventory

- Source: `p1458/phdnews@1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Evidence: source inspection at the pinned commit; line numbers are source-relative.
- This is a static inventory. It does not claim that every route/anchor resolves in the deployed runtime.

## Top navigation

Source: `gatsby-site/src/components/top-nav.js`, blob `7691a24412bba153fac680353c2eb9f8c67bfea6`.

### Active menu items

| Order | Label | Destination | Icon class |
|---:|---|---|---|
| 1 | اخبار فوق دکتری | `/channels/postdoctoral-research/` | `i-de pl-3` |
| 2 | اخبار آزمون دکتری | `/channels/phd-test/` | `i-lc pl-3` |
| 3 | اخبار دکتری بدون آزمون | `/channels/دکتری-بدون-آزمون/` | `i-id pl-3` |
| 4 | اخبار مصاحبه دکتری | `/channels/phd-interview/` | `i-rb pl-3` |
| 5 | بحث ها (تبادل نظرات) | `/topics/` | `i-ua pl-3` |
| 6 | منابع استعداد تحصیلی | `/channels/phd-academic-aptitude/` | `i-df pl-3` |

Three candidates in the same menu block are commented out and not active: English language test (`/channels/english-language-test/`), research-based PhD (`/channels/research-based-phd/`), and PhD tuition (`/channels/phd-tuition/`). Preserve them as inactive source evidence, not canonical active links.

### Other controls and behavior

- Home control uses `handleHomeNav`: on home it calls `goToTop`, elsewhere `goToHome`.
- On non-home routes the site name navigates home; a second link targets `/#about-phdnews`. On home, the corresponding link uses `SharpNavigate` to the `about-phdnews` anchor.
- Menu visibility and options visibility are independent React state values toggled through `TogglePostAction`.
- LinkedIn: `https://www.linkedin.com/company/phdnews/`; Instagram: `https://www.instagram.com/phdnews.ir/`.
- Back control appears only when `location.state.key.length` is truthy and calls `navigate(-1)`.
- Refresh control appears after polling `document.getElementById('___gatsby').dataset.updateAvailable` every second; it reloads the page when the marker is `true`.
- The options panel contains `TwitterShare` with `shareUrl`, and `CopyText` with the same value, initial text “کپی کردن لینک”, success text “با موفقیت کپی شد!”, `noChangeText`, and icon class `i-lk`. `shareUrl` is `siteUrl` plus either explicit `sharePath` or decoded `currentPath`.
- The navigation uses fixed/absolute positioning based on `fixNav`, and the CSS module contains responsive hiding/width classes at 1300, 666 and 436 px breakpoints.

## Footer

Source: `gatsby-site/src/components/footer.js`, blob `6ebee31a3d308c276115041c226fda30984fcf4d`.

### Active content groups

| Group | Primary link | Additional active disclosure/content |
|---|---|---|
| Interview | `/channels/phd-interview/` — اخبار مصاحبه دکتری ۱۴۰۱ | Native `details/summary` “زمان مصاحبه دکتری ۱۴۰۱”; inline link to the same channel's `news` anchor. A separate “تجربیات مصاحبه” disclosure is commented out. |
| Academic aptitude | `/channels/phd-academic-aptitude/` — منابع و کلاس استعداد تحصیلی دکتری ۱۴۰۲, `description` anchor | Native disclosure “استعداد تحصیلی چیست؟”; links to home anchors `استعداد-تحصیلی-دکتری` and `تبادل-نظر-استعداد-تحصیلی-دکتری`, plus the channel `description` anchor. |
| PhD test | `/channels/phd-test/` — آزمون دکتری ۱۴۰۲ به همراه تبادل نظر آزمون دکتری ۱۴۰۱ | The adjacent English-language-test disclosure is commented out. |
| Postdoctoral | `/channels/postdoctoral-research/` — پسادکتری چیست و اخبار فوق دکتری در ایران | No active nested disclosure observed in this group. |
| Without-exam PhD | `/channels/دکتری-بدون-آزمون/` — اخبار دکتری بدون آزمون ۱۴۰۱ | Disclosure “زمان ثبت نام دکتری بدون آزمون دانشگاه های مختلف چه موقع است؟”; links include `/hashtags/سایت_انتخاب_رشته_دکتری_آزاد/`, home anchors `about-phdnews` and `تقویم-دکتری-بدون-آزمون`, and article `/shared/647f/دکتری-بدون-آزمون-چیست-1648384303892/`. Also contains direct LinkedIn and Instagram links. |
| Free-choice deadline | `/hashtags/مهلت_انتخاب_رشته_دکتری_دانشگاه_آزاد/` — مهلت انتخاب رشته دکتری دانشگاه آزاد ۱۴۰۱ | Disclosure “ثبت نام انتخاب رشته دکتری آزاد کجاست؟”; nested links point to home anchors `phdnews`, `phd-interview-news`, and `آخرین-اخبار-آزمون-دکتری`. |

Inactive footer source blocks include research-based PhD and tuition groups. These are commented-out JSX, not active navigation. The inline NavItem records also carry hover titles, CSS classes, active classes, and optional icon classes; preserve those fields in the structured navigation model rather than reducing each item to title+URL.

### Footer controls and static content

- A “بازگشت به بالا” control calls `goToTop`.
- The top banner uses a fixed 1920×450 image pair: `https://phdnews.github.io/m/a/b/1920x450.webp` and `https://phdnews.github.io/m/a/b/1920x450.jpg`; it also renders `PwaHelp`.
- The lower social/action strip contains dynamic Instagram (`instagram` site metadata), Twitter (`https://twitter.com/${twitterSite}`), a PWA install anchor `#install-phd-news-app`, and an email-newsletter action that opens `SubscribeModelForm`.
- The logo appears conditionally after the footer intersection observer sets `isVisable`.
- Footer text warns that `phdnews.ir` is the only valid site address; copyright text includes the ۱۴۰۱–۱۳۸۹ range.
- Responsive layout changes column spans at 900 and 490 px, hides selected copy at 666/436 px, and makes the lower action strip horizontally scrollable at smaller widths.

## Runtime adapter and next validation

- Implemented in `runtime/interactions/navigation.mjs` and tested in `tests/js/navigation.test.mjs`: six active top-nav items, 18 footer NavItem call sites, independent menu/options state, outside-click closure, home/back/update controls, same-path anchor and scroll-to-top actions, cross-route navigation state, active-path matching, share URL decoding, and source-backed social destinations.
- The adapter is callback-driven and does not access browser globals. Its tests verify deterministic behavior, not actual browser layout, focus, keyboard, or responsive visibility.

## Provenance and next validation

- All source file blob IDs above are from the pinned Gatsby source file manifest.
- `nav-item.js` (blob `14576df8b41fea8b3316d373eed2ae76aaaae23e`) is the implementation authority: it decodes `currentPath` and compares it exactly with `itemPath`; on exact match with `toId` it renders a native same-page anchor, and on exact match without `toId` it renders a button-like span that smooth-scrolls to the top. Otherwise it renders Gatsby Link to `itemPath + #toId`, setting navigation state `{sts: true}`. The active class defaults to `fw-600`; non-exact paths also receive the active class when `currentPath.includes(itemPath)`. Title falls back from `hoverTitle` to `itemTitle`; icon rendering preserves the full `iconClass` string inside the legacy `i-R0 i-I ml-6` classes. Children override the displayed title.
- Still required: verify all destinations against the pinned Build route inventory; enumerate every Footer NavItem's full prop tuple and all external links; inspect TopNav's complete options panel and CopyText/TwitterShare behavior; verify actual responsive visibility and interactions in a running browser.
