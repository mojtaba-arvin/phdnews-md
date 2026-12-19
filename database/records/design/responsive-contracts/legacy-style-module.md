---
id: responsive_contract:legacy-style-module
type: responsive_contract
schema_version: 1
name: Legacy PhDNews style-module responsive contract
scope: gatsby-site/src/components/style-modules/all.module.scss
breakpoint_ids:
- design_token:breakpoint.max-width-1120px
- design_token:breakpoint.max-width-1180px
- design_token:breakpoint.max-width-1300px
- design_token:breakpoint.max-width-1500px
- design_token:breakpoint.max-width-1720px
- design_token:breakpoint.max-width-315px
- design_token:breakpoint.max-width-355px
- design_token:breakpoint.max-width-370px
- design_token:breakpoint.max-width-436px
- design_token:breakpoint.max-width-460px
- design_token:breakpoint.max-width-468px
- design_token:breakpoint.max-width-490px
- design_token:breakpoint.max-width-564px
- design_token:breakpoint.max-width-666px
- design_token:breakpoint.max-width-768px
- design_token:breakpoint.max-width-900px
- design_token:breakpoint.min-width-2100px
rules:
- id: style-module-media-line-700
  state: active
  query: '@media only screen and (max-width : 355px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 700
  line_end: 724
  breakpoint_ids:
  - design_token:breakpoint.max-width-355px
  source_excerpt: "@media only screen and (max-width : 355px) {\n    .style-avatar-col{\n        min-width: 32px;\n        flex-basis: 32px;\n        padding: 12px 6px !important;\n    }\n    .style-avatar-container{\n        width: 32px;\n        height: 32px;\n    }\n    .style-avatar-img{\n        width: 32px;\n        height: 32px;\n        background-size: 32px;\n    }\n    .style-avatar-icon{\n        font-size: $fs-20;\n    }\n    .style-avatar-as-child, .style-avatar-as-parent{\n        right: 48%;\n    }\n    .style-avatar-as-parent{\n        top: 44px;\n    }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-749
  state: active
  query: '@media only screen and (max-width : 355px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 749
  line_end: 759
  breakpoint_ids:
  - design_token:breakpoint.max-width-355px
  source_excerpt: "@media only screen and (max-width : 355px) {\n    // same as avatar\n\n    .style-circle{\n        right: 15px;\n    }\n    .style-parent{\n        right: 21px;\n    }\n\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-853
  state: active
  query: '@media only screen and (max-width : 355px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 853
  line_end: 857
  breakpoint_ids:
  - design_token:breakpoint.max-width-355px
  source_excerpt: "@media only screen and (max-width : 355px) {\n    .style-comment-actions-inside{\n        margin-right: 34px;\n    }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-859
  state: active
  query: '@media only screen and (max-width : 315px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 859
  line_end: 863
  breakpoint_ids:
  - design_token:breakpoint.max-width-315px
  source_excerpt: "@media only screen and (max-width : 315px) {\n    .style-action-btn-text{\n        display: none\n    }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1130
  state: active
  query: '@media only screen and (max-width : 468px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1130
  line_end: 1139
  breakpoint_ids:
  - design_token:breakpoint.max-width-468px
  source_excerpt: "@media only screen and (max-width : 468px) {\n    .style-post-body{\n        blockquote{\n            margin-block-start: 0.25em;\n            margin-block-end: 0.25em;\n            margin-inline-start: 5px;\n            margin-inline-end: 5px;\n        }\n    }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1193
  state: active
  query: '@media only screen and (max-width : 564px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1193
  line_end: 1207
  breakpoint_ids:
  - design_token:breakpoint.max-width-564px
  source_excerpt: "@media only screen and (max-width : 564px) {\n    .style-hashtag {\n        height: 40px;\n        flex: 0 0 100%;\n        max-width: 100%;\n    }\n    .style-hashtags{\n        max-height: 80px;\n        overflow: hidden;\n        margin-bottom: 0 !important;\n    }\n    .style-more-hashtags{\n        display: flex;\n    }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1233
  state: commented_out
  query: '@media only screen and (max-width : 355px) {'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1233
  line_end: 1233
  breakpoint_ids: []
  source_excerpt: '// @media only screen and (max-width : 355px) {'
  description: Commented-out source media rule; not treated as active responsive behavior.
- id: style-module-media-line-1339
  state: active
  query: '@media only screen and (-webkit-min-device-pixel-ratio: 2), only screen and (   min--moz-device-pixel-ratio: 2), only screen and (     -o-min-device-pixel-ratio: 2/1), only screen and (        min-device-pixel-ratio: 2), only screen and (                min-resolution: 192dpi), only screen and (                min-resolution: 2dppx)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1339
  line_end: 1350
  breakpoint_ids: []
  source_excerpt: "@media\n    only screen and (-webkit-min-device-pixel-ratio: 2),\n    only screen and (   min--moz-device-pixel-ratio: 2),\n    only screen and (     -o-min-device-pixel-ratio: 2/1),\n    only screen and (        min-device-pixel-ratio: 2),\n    only screen and (                min-resolution: 192dpi),\n    only screen and (                min-resolution: 2dppx) {\n        .style-header-background {\n            background-image: url(https://phdnews.github.io/m/a/h/400x247.png);\n            background-size: 210px auto;\n        }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1351
  state: active
  query: '@media only screen and (-webkit-min-device-pixel-ratio: 3), only screen and (   min--moz-device-pixel-ratio: 3), only screen and (     -o-min-device-pixel-ratio: 3/1), only screen and (        min-device-pixel-ratio: 3), only screen and (                min-resolution: 3dppx)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1351
  line_end: 1361
  breakpoint_ids: []
  source_excerpt: "@media\n    only screen and (-webkit-min-device-pixel-ratio: 3),\n    only screen and (   min--moz-device-pixel-ratio: 3),\n    only screen and (     -o-min-device-pixel-ratio: 3/1),\n    only screen and (        min-device-pixel-ratio: 3),\n    only screen and (                min-resolution: 3dppx) {\n        .style-header-background {\n            background-image: url(https://phdnews.github.io/m/a/h/800x494.png);\n            background-size: 210px auto;\n        }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1364
  state: active
  query: '@media only screen and (max-width : 768px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1364
  line_end: 1369
  breakpoint_ids:
  - design_token:breakpoint.max-width-768px
  source_excerpt: "@media only screen and (max-width : 768px) {\n    .style-header-background {\n        background-image: url(https://phdnews.github.io/m/a/h/143x124.png);\n        background-size: 143px auto;\n    }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1370
  state: active
  query: '@media only screen and (max-width : 768px) and (-webkit-min-device-pixel-ratio: 2), only screen and (max-width : 768px) and (   min--moz-device-pixel-ratio: 2), only screen and (max-width : 768px) and (     -o-min-device-pixel-ratio: 2/1), only screen and (max-width : 768px) and (        min-device-pixel-ratio: 2), only screen and (max-width : 768px) and (                min-resolution: 192dpi), only screen and (max-width : 768px) and (                min-resolution: 2dppx)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1370
  line_end: 1381
  breakpoint_ids:
  - design_token:breakpoint.max-width-768px
  source_excerpt: "@media\n    only screen and (max-width : 768px) and (-webkit-min-device-pixel-ratio: 2),\n    only screen and (max-width : 768px) and (   min--moz-device-pixel-ratio: 2),\n    only screen and (max-width : 768px) and (     -o-min-device-pixel-ratio: 2/1),\n    only screen and (max-width : 768px) and (        min-device-pixel-ratio: 2),\n    only screen and (max-width : 768px) and (                min-resolution: 192dpi),\n    only screen and (max-width : 768px) and (                min-resolution: 2dppx) {\n        .style-header-background {\n            background-image: url(https://phdnews.github.io/m/a/h/285x247.png);\n            background-size: 153px auto;\n        }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1385
  state: active
  query: '@media only screen and (max-width : 460px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1385
  line_end: 1392
  breakpoint_ids:
  - design_token:breakpoint.max-width-460px
  source_excerpt: "@media only screen and (max-width : 460px) {\n    .style-header-background {\n        min-width: 100px;\n        background-image: url(https://phdnews.github.io/m/a/h/100x124.png);\n        background-size: 100px auto;\n        \n    }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1396
  state: active
  query: '@media only screen and (max-width : 370px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1396
  line_end: 1402
  breakpoint_ids:
  - design_token:breakpoint.max-width-370px
  source_excerpt: "@media only screen and (max-width : 370px) {\n    .style-header-background {\n        background-image: url(https://phdnews.github.io/m/a/h/100x124.png);\n        background-size: 100px auto;\n        background-position: -8px center;\n    }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1424
  state: active
  query: '@media only screen and (max-width : 1720px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1424
  line_end: 1431
  breakpoint_ids:
  - design_token:breakpoint.max-width-1720px
  source_excerpt: "@media only screen and (max-width : 1720px) {\n    .style-header-out-left {\n        right: -100px;\n    }\n    .style-header-out-right {\n        left: -100px;\n    }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1432
  state: active
  query: '@media only screen and (max-width : 1500px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1432
  line_end: 1436
  breakpoint_ids:
  - design_token:breakpoint.max-width-1500px
  source_excerpt: "@media only screen and (max-width : 1500px) {\n    .style-header-out-background {\n        display: none;\n    }\n  }"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1530
  state: active
  query: '@media only screen and (min-width : 2100px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1530
  line_end: 1535
  breakpoint_ids:
  - design_token:breakpoint.min-width-2100px
  source_excerpt: "@media only screen and (min-width : 2100px) {\n    .style-banner-background{\n        object-fit: unset;\n        object-position: unset;\n    }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1552
  state: active
  query: '@media all and (display-mode: standalone)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1552
  line_end: 1556
  breakpoint_ids: []
  source_excerpt: "@media all and (display-mode: standalone) {\n    .style-standalone-none{\n        display: none !important;\n    }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1564
  state: active
  query: '@media only screen and (max-width : 1300px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1564
  line_end: 1589
  breakpoint_ids:
  - design_token:breakpoint.max-width-1300px
  source_excerpt: "@media only screen and (max-width : 1300px) {\n    \n    // display\n    .style-none1300{\n        display: none !important;\n    }\n\n    // font\n    .style-fs18-screen1300{\n        font-size: $fs-18 !important;\n    }\n\n    // width\n    .style-w45vw-screen1300{\n        width: 45vw !important;\n    }\n    .style-w50vw-screen1300{\n        width: 50vw !important;\n    }\n\n    // border\n    .style-radius0-screen1300{\n        @include border-radius(0);\n    }\n\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1591
  state: commented_out
  query: '@media only screen and (max-width : 1160px) {'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1591
  line_end: 1591
  breakpoint_ids: []
  source_excerpt: '// @media only screen and (max-width : 1160px) {'
  description: Commented-out source media rule; not treated as active responsive behavior.
- id: style-module-media-line-1597
  state: active
  query: '@media only screen and (max-width : 1180px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1597
  line_end: 1602
  breakpoint_ids:
  - design_token:breakpoint.max-width-1180px
  source_excerpt: "@media only screen and (max-width : 1180px) {\n    // display\n    .style-none1180{\n        display: none !important;\n    }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1603
  state: active
  query: '@media only screen and (max-width : 1120px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1603
  line_end: 1607
  breakpoint_ids:
  - design_token:breakpoint.max-width-1120px
  source_excerpt: "@media only screen and (max-width : 1120px) {\n    .style-none1120{\n        display: none !important;\n    }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1609
  state: active
  query: '@media only screen and (max-width : 900px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1609
  line_end: 1695
  breakpoint_ids:
  - design_token:breakpoint.max-width-900px
  source_excerpt: "@media only screen and (max-width : 900px) {\n\n    // display\n    .style-none900{\n        display: none !important;\n    }\n    .style-flex900{\n        display: flex !important;\n    }\n    // .style-block900{\n    //     display: block !important;\n    // }\n\n    // position\n    .style-relative900{\n        position: relative !important;\n    }\n    // .style-top0-screen768{\n    //     top: 0 !important;\n    // }\n\n    //\n    .style-flex-basis-auto900{\n        flex-basis: auto !important;\n    }\n\n    // width\n    .style-w100-screen900{\n        width: 100% !important;\n    }\n    .style-w50-screen900{\n        width: 50% !important;\n    }\n    .style-w60vw-screen900{\n        width: 60vw !important;\n    }\n\n    \n    // max-with\n    .style-mw100-screen900{\n        max-width: 100% !important;\n    }\n    .style-mw314vw-screen900{\n        max-width: 314px !important;\n    }\n    .style-mw634vw-screen900{\n        max-width: 634px !important;\n    }\n\
    \    \n    // margin\n    .style-mb1-screen900{\n        margin-bottom: 1rem !important;\n    }\n    .style-ml1-screen900{\n        margin-left: 1rem !important;\n    }\n    .style-mt1-screen900{\n        margin-top: 1rem !important;\n    }\n    .style-mt0-screen900{\n        margin-top: 0 !important;\n    }\n    .style-mr0-screen900{\n        margin-right: 0 !important;\n    }\n    .style-ml0-screen900{\n        margin-left: 0 !important;\n    }\n    .style-mb0-screen900{\n        margin-bottom: 0 !important;\n    }\n    .style-mxauto-screen900{\n        margin: 0 auto !important;\n    }\n\n    // grid\n    .style-col6-screen900{\n        -webkit-box-flex: 0;\n        -ms-flex: 0 0 50%;\n        flex: 0 0 50%;\n        max-width: 50%;\n    }\n    .style-min-h193-screen900{\n        min-height: 193px;\n    }\n\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1696
  state: commented_out
  query: '@media only screen and (max-width : 768px) {'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1696
  line_end: 1696
  breakpoint_ids: []
  source_excerpt: '// @media only screen and (max-width : 768px) {'
  description: Commented-out source media rule; not treated as active responsive behavior.
- id: style-module-media-line-1699
  state: active
  query: '@media only screen and (max-width : 666px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1699
  line_end: 1752
  breakpoint_ids:
  - design_token:breakpoint.max-width-666px
  source_excerpt: "@media only screen and (max-width : 666px) {\n\n    // display\n    .style-none666{\n        display: none !important;\n    }\n    .style-block666{\n        display: block !important;\n    }\n\n    // margin\n    .style-mr0-screen666{\n        margin-right: 0 !important;\n    }\n    .style-ml0-screen666{\n        margin-left: 0 !important;\n    }\n    .style-mt1-screen666{\n        margin-top: 1rem !important;\n    }\n    .style-mr1-screen666{\n        margin-right: 1rem !important;\n    }\n\n    // width\n    .style-w100-screen666{\n        width: 100% !important;\n    }\n    .style-max-w634-screen666{\n        max-width: 634px !important;\n    }\n\n    .style-min-w640-screen666{\n        min-width: 640px !important;\n    }\n    .style-min-w85-screen666{\n        min-width: 85px !important;\n    }\n\n    .style-max-h-unset666{\n        max-height: unset !important;\n    }\n\n    // border\n    .style-radius0-screen666{\n        @include border-radius(0);\n    }\n\n  \
    \  // font\n    .style-fs22-screen666{\n        font-size: $fs-22 !important;\n    }\n\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1753
  state: commented_out
  query: '@media only screen and (max-width : 618px) {'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1753
  line_end: 1753
  breakpoint_ids: []
  source_excerpt: '// @media only screen and (max-width : 618px) {'
  description: Commented-out source media rule; not treated as active responsive behavior.
- id: style-module-media-line-1756
  state: active
  query: '@media only screen and (max-width : 490px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1756
  line_end: 1770
  breakpoint_ids:
  - design_token:breakpoint.max-width-490px
  source_excerpt: "@media only screen and (max-width : 490px) {\n\n    // display\n    .style-none490{\n        display: none !important;\n    }\n\n    // grid\n    .style-col12-screen490{\n        -webkit-box-flex: 0;\n        -ms-flex: 0 0 100%;\n        flex: 0 0 100%;\n        max-width: 100%;\n    }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1773
  state: active
  query: '@media only screen and (max-width : 460px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1773
  line_end: 1791
  breakpoint_ids:
  - design_token:breakpoint.max-width-460px
  source_excerpt: "@media only screen and (max-width : 460px) {\n\n    // display\n    .style-none460{\n        display: none !important;\n    }\n    // font\n    .style-fs14-screen460{\n        font-size: $fs-14 !important;\n    }\n\n    // grid\n    // .style-col6-screen460{\n    //     -webkit-box-flex: 0;\n    //     -ms-flex: 0 0 50%;\n    //     flex: 0 0 50%;\n    //     max-width: 50%;\n    // }\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1793
  state: active
  query: '@media only screen and (max-width : 436px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1793
  line_end: 1838
  breakpoint_ids:
  - design_token:breakpoint.max-width-436px
  source_excerpt: "@media only screen and (max-width : 436px) {\n\n    // display\n    .style-none436{\n        display: none !important;\n    }\n    .style-block436{\n        display: block !important;\n    }\n    .style-border-unset436{\n        border: unset !important;\n    }\n\n    // padding\n    .style-pr6-screen436{\n        padding-right: 6px !important;\n    }\n    .style-pl6-screen436{\n        padding-left: 6px !important;\n    }\n\n    // margin\n    .style-ml6-screen436{\n        margin-left: 6px !important;\n    }\n    \n    // width\n    .style-w100-screen436{\n        width: 100% !important;\n    }\n    .style-mw100-screen436{\n        max-width: 100% !important;\n    }\n    .style-w40-sceen436{\n        width: 40px !important;\n    }\n\n\n    .style-max-h180-screen436{\n        max-height: 180px !important;\n    }\n\n    \n\n\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1840
  state: active
  query: '@media only screen and (max-width : 370px)'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1840
  line_end: 1855
  breakpoint_ids:
  - design_token:breakpoint.max-width-370px
  source_excerpt: "@media only screen and (max-width : 370px) {\n\n    // margin\n    .style-mr0-screen370{\n        margin-right: 0 !important;\n    }\n    .style-ml0-screen370{\n        margin-left: 0 !important;\n    }\n\n    // font\n    .style-fs14-screen370{\n        font-size: $fs-14 !important;\n    }\n\n}"
  description: Active source responsive rule; declarations remain component-specific.
- id: style-module-media-line-1857
  state: commented_out
  query: '@media only screen and (max-width : 320px) {'
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  line_start: 1857
  line_end: 1857
  breakpoint_ids: []
  source_excerpt: '// @media only screen and (max-width : 320px) {'
  description: Commented-out source media rule; not treated as active responsive behavior.
provenance:
  origin: legacy_migration
  recorded_at: '2026-12-19T00:00:00Z'
  extraction_run: phdnews-design-system-promotion-build-31e75b2f
  source_repository: p1458/phdnews
  source_commit: 1f40bbc99331b82e53b96a21c5b09a392fe1a2d4
  source_build_commit: 31e75b2f20d89b7b19db34a005246ea83cd8fae3
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  extractor_version: clean-design-system-promoter/1
  mapping_rule_version: design-system-to-canonical/1
legacy:
  source_style_file_count: 31
  application_style_file_count: 9
  vendor_style_file_count_excluded: 22
  style_module_file_count: 1
  media_block_counts:
    total: 30
    active: 25
    commented_out: 5
  active_width_breakpoint_count: 17
  commented_width_conditions:
  - - max
    - '355'
    - px
  - - max
    - '1160'
    - px
  - - max
    - '768'
    - px
  - - max
    - '618'
    - px
  - - max
    - '320'
    - px
  literal_component_declarations_excluded:
    count: 481
    property_counts:
      -moz-transition: 1
      -ms-flex: 3
      -ms-flex-direction: 1
      -ms-flex-pack: 3
      -ms-flex-wrap: 1
      -o-transition: 1
      -webkit-box-direction: 1
      -webkit-box-flex: 2
      -webkit-box-orient: 1
      -webkit-box-pack: 4
      -webkit-overflow-scrolling: 1
      -webkit-transition: 1
      align-items: 1
      animation: 1
      animation-delay: 9
      background: 15
      background-color: 34
      background-image: 10
      background-position: 3
      background-repeat: 3
      background-size: 10
      border: 9
      border-bottom: 2
      border-bottom-left-radius: 1
      border-bottom-right-radius: 1
      border-collapse: 1
      border-left: 1
      border-right: 1
      border-spacing: 1
      border-top: 1
      border-top-left-radius: 1
      border-top-right-radius: 1
      bottom: 1
      color: 30
      content: 3
      content-visibility: 1
      display: 27
      fill: 1
      filter: 2
      flex: 5
      flex-basis: 3
      flex-direction: 1
      flex-wrap: 1
      float: 1
      font-size: 1
      font-style: 3
      font-weight: 3
      height: 27
      justify-content: 4
      left: 5
      letter-spacing: 1
      line-height: 3
      list-style: 2
      margin: 9
      margin-block-end: 2
      margin-block-start: 2
      margin-bottom: 6
      margin-inline-end: 2
      margin-inline-start: 2
      margin-left: 10
      margin-right: 10
      margin-top: 8
      max-height: 13
      max-width: 22
      min-height: 11
      min-width: 16
      object-fit: 2
      object-position: 3
      opacity: 5
      outline: 1
      overflow: 3
      overflow-x: 2
      overflow-y: 2
      padding: 10
      padding-bottom: 2
      padding-left: 4
      padding-right: 2
      padding-top: 1
      position: 9
      right: 13
      text-align: 6
      top: 18
      transform: 3
      transition: 1
      white-space: 1
      width: 29
    sample_exclusions:
    - line: 10
      property: position
      value: relative
    - line: 13
      property: position
      value: absolute !important
    - line: 16
      property: position
      value: fixed !important
    - line: 19
      property: position
      value: -webkit-sticky !important
    - line: 20
      property: position
      value: sticky !important
    - line: 23
      property: -webkit-box-pack
      value: justify
    - line: 24
      property: justify-content
      value: space-between!important
    - line: 27
      property: -webkit-box-pack
      value: start!important
    - line: 28
      property: -ms-flex-pack
      value: start!important
    - line: 29
      property: justify-content
      value: flex-start!important
    - line: 32
      property: -webkit-box-pack
      value: end!important
    - line: 33
      property: -ms-flex-pack
      value: end!important
    - line: 34
      property: justify-content
      value: flex-end!important
    - line: 37
      property: -webkit-box-pack
      value: center!important
    - line: 38
      property: -ms-flex-pack
      value: center!important
    - line: 39
      property: justify-content
      value: center!important
    - line: 42
      property: align-items
      value: stretch!important
    - line: 45
      property: -ms-flex-wrap
      value: wrap!important
    - line: 46
      property: flex-wrap
      value: wrap!important
    - line: 49
      property: display
      value: -ms-flexbox!important
    - line: 50
      property: display
      value: flex!important
    - line: 53
      property: display
      value: inline !important
    - line: 56
      property: display
      value: inline-block !important
    - line: 59
      property: display
      value: block !important
    - line: 62
      property: display
      value: none !important
    - line: 65
      property: text-align
      value: center
    - line: 68
      property: text-align
      value: left
    - line: 71
      property: text-align
      value: right
    - line: 74
      property: color
      value: '#0c6e15'
    - line: 77
      property: color
      value: rgba(199, 0, 0, 0.8)
    - line: 80
      property: color
      value: '#1a53095e !important'
    - line: 83
      property: color
      value: '#68280b82 !important'
    - line: 86
      property: color
      value: '#7c0a0a !important'
    - line: 89
      property: color
      value: '#7c1d0d !important'
    - line: 93
      property: color
      value: '#1971be'
    - line: 96
      property: color
      value: '#1e2a5a'
    - line: 100
      property: color
      value: '#fff !important'
    - line: 103
      property: color
      value: rgba(255, 255, 255, 0.68)
    - line: 106
      property: color
      value: '#010101'
    - line: 109
      property: color
      value: rgba(0, 0, 0, 0.85)
    reason: Component-specific literal declarations have no shared source token identity; preserve them in the pinned stylesheet rather than inventing global tokens.
  token_policy: Promote source variables, custom properties, font-family declarations and active media-query breakpoints. Keep component-specific literal declarations in the pinned stylesheet unless a reusable source token identity exists.
---
