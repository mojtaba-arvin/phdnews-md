---
{
  "id": "menu:footer-actions",
  "type": "menu",
  "schema_version": 1,
  "name": "Footer action strip",
  "location": "footer",
  "locale": "fa",
  "items": [
    {
      "id": "menu_item:footer-action-01",
      "label": "بازگشت به بالا",
      "position": 0,
      "visibility": {
        "state": "active",
        "active": true
      },
      "legacy": {
        "source_action": {
          "kind": "back_to_top",
          "label": "بازگشت به بالا",
          "behavior": "goToTop"
        },
        "source_path": "gatsby-site/src/components/footer.js"
      },
      "action": {
        "kind": "scroll_to_top",
        "behavior": "goToTop"
      }
    },
    {
      "id": "menu_item:footer-action-02",
      "label": "بنر پایانی",
      "position": 1,
      "visibility": {
        "state": "active",
        "active": true
      },
      "legacy": {
        "source_action": {
          "kind": "banner",
          "images": [
            "https://phdnews.github.io/m/a/b/1920x450.webp",
            "https://phdnews.github.io/m/a/b/1920x450.jpg"
          ],
          "dimensions": "1920x450",
          "also_renders": "PwaHelp"
        },
        "source_path": "gatsby-site/src/components/footer.js"
      },
      "action": {
        "kind": "banner",
        "media_ids": [
          "media_asset:remote-321f59bd30c1a0d5c627",
          "media_asset:remote-df3394b065bec5203741"
        ],
        "dimensions": "1920x450",
        "also_renders": "PwaHelp"
      }
    },
    {
      "id": "menu_item:footer-action-03",
      "label": "اینستاگرام",
      "position": 2,
      "visibility": {
        "state": "active",
        "active": true
      },
      "legacy": {
        "source_action": {
          "kind": "social_instagram",
          "url": "site metadata: instagram"
        },
        "source_path": "gatsby-site/src/components/footer.js"
      },
      "action": {
        "kind": "open_site_setting_url",
        "setting_id": "site_setting:instagram"
      }
    },
    {
      "id": "menu_item:footer-action-04",
      "label": "توییتر",
      "position": 3,
      "visibility": {
        "state": "active",
        "active": true
      },
      "legacy": {
        "source_action": {
          "kind": "social_twitter",
          "url_template": "https://twitter.com/${twitterSite}"
        },
        "source_path": "gatsby-site/src/components/footer.js"
      },
      "action": {
        "kind": "url_template",
        "template": "https://twitter.com/${twitterSite}",
        "setting_id": "site_setting:twittersite"
      }
    },
    {
      "id": "menu_item:footer-action-05",
      "label": "نصب اپلیکیشن",
      "position": 4,
      "visibility": {
        "state": "active",
        "active": true
      },
      "legacy": {
        "source_action": {
          "kind": "pwa_install",
          "anchor": "#install-phd-news-app",
          "behavior": "SharpNavigate"
        },
        "source_path": "gatsby-site/src/components/footer.js"
      },
      "destination": {
        "kind": "internal",
        "target_id": "page:home",
        "target_type": "page_definition",
        "anchor": "install-phd-news-app"
      },
      "action": {
        "kind": "navigate_anchor",
        "behavior": "SharpNavigate"
      }
    },
    {
      "id": "menu_item:footer-action-06",
      "label": "خبرنامه",
      "position": 5,
      "visibility": {
        "state": "active",
        "active": true
      },
      "legacy": {
        "source_action": {
          "kind": "newsletter",
          "behavior": "opens SubscribeModelForm"
        },
        "source_path": "gatsby-site/src/components/footer.js"
      },
      "action": {
        "kind": "open_modal",
        "modal": "SubscribeModelForm",
        "behavior": "opens SubscribeModelForm"
      }
    },
    {
      "id": "menu_item:footer-action-07",
      "label": "لوگو",
      "position": 6,
      "visibility": {
        "state": "active",
        "active": true
      },
      "legacy": {
        "source_action": {
          "kind": "logo",
          "condition": "footer intersection observer sets isVisable"
        },
        "source_path": "gatsby-site/src/components/footer.js"
      },
      "action": {
        "kind": "visibility_condition",
        "condition": "footer intersection observer sets isVisable"
      }
    },
    {
      "id": "menu_item:footer-action-08",
      "label": "اطلاعیه قانونی",
      "position": 7,
      "visibility": {
        "state": "active",
        "active": true
      },
      "legacy": {
        "source_action": {
          "kind": "legal_notice",
          "text": "phdnews.ir is the only valid site address; copyright range ۱۳۸۹–۱۴۰۱"
        },
        "source_path": "gatsby-site/src/components/footer.js"
      },
      "action": {
        "kind": "text",
        "text": "phdnews.ir is the only valid site address; copyright range ۱۳۸۹–۱۴۰۱"
      }
    }
  ],
  "provenance": {
    "origin": "legacy_migration",
    "recorded_at": "2026-12-18T00:00:00Z",
    "extraction_run": "phdnews-canonical-promotion-build-31e75b2f",
    "source_repository": "p1458/phdnews",
    "source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
    "source_build_commit": "31e75b2f20d89b7b19db34a005246ea83cd8fae3",
    "source_path": "gatsby-site/src/components/footer.js",
    "extractor_version": "canonical-markdown-promoter/1",
    "mapping_rule_version": "build-to-canonical/1"
  },
  "legacy": {
    "source_file": "gatsby-site/src/components/footer.js",
    "source_blob": "6ebee31a3d308c276115041c226fda30984fcf4d"
  }
}
---
