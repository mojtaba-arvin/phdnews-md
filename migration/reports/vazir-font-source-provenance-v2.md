# Vazir font source provenance — current state

> Current implementation and verification status. The original source-identification snapshot is preserved unchanged in [vazir-font-source-provenance.md](vazir-font-source-provenance.md).

## Source identity

- Package: `vazir-font`
- Package version: `30.1.0`
- Upstream project: [rastikerdar/vazirmatn](https://github.com/rastikerdar/vazirmatn)
- Upstream tag: [`v30.1.0`](https://github.com/rastikerdar/vazirmatn/tree/v30.1.0)
- Dereferenced commit: `68833b2c255d96d38b517acdf327b6367e9e8d67`
- Annotated tag object: `fafd31fb03f7f783120f2a4e860ac2507b89056c`
- Tag signature: unsigned; GitHub reports `verified: false`, reason `unsigned`.
- Package author: Saber Rastikerdar
- Package metadata license: `OFL`
- License file: `OFL.txt`, SIL Open Font License 1.1, Git blob SHA-1 `e8bd0a93a178e3c40040072d2343be7d2f3f4d31`, 4,388 bytes.
- Package metadata: `package.json`, Git blob SHA-1 `a10de89ab6adcb74f934ac743bb8521ac8d3b080`, 689 bytes.
- Source CSS: `dist/font-face.css`, Git blob SHA-1 `59ce3a764b9cea3d14fc2a46e3851ebe0fea07a1`, 1,939 bytes.
- Upstream tag date: 2021-08-23.

The npm package metadata and the upstream tag both identify version 30.1.0 and OFL licensing. The upstream tag is not cryptographically signed. This report therefore records immutable Git object identities and the included license text, not a verified publisher signature. The package is marked deprecated by npm; retain this exact version for source fidelity and treat any migration to Vazirmatn as a separate compatibility decision.

## Exact binary inventory

The preserved site stylesheet references two faces and four legacy formats. The upstream tag contains all eight exact files:

| Face | Weight | Format | Upstream path | Size (bytes) | Git blob SHA-1 | SHA-256 |
|---|---:|---|---|---:|---|---|
| Regular | 400 | EOT | `dist/Vazir-Regular.eot` | 100434 | `1359456073c9ba1038c848bbc3f8fafd1653ec93` | `d9793ae87f3e7d6f420a669dc63af6ba5debd0dfa69dceef8714556dd8b8a4a4` |
| Regular | 400 | WOFF2 | `dist/Vazir-Regular.woff2` | 43440 | `cb95c4f20e8b86eb9aa66b1e53f4e02b409872c7` | `d783603a0dd07db6896ecd8a3460e2256a48dca62373a0478706a05490c1a2d8` |
| Regular | 400 | WOFF | `dist/Vazir-Regular.woff` | 54684 | `c397650b0b1dc4ade53768460a8fc6ba0898aa7b` | `d8ac444cba062f8881a04ae6c2c1b64f8e783d24077ccaeb3b253e45b0e3f68c` |
| Regular | 400 | TTF | `dist/Vazir-Regular.ttf` | 100236 | `7fd8033aecca4c5946ebd91bd3ac8af380839be4` | `7bc35750358416a6a7189b02d39b945605b8f2fc6a425521c41051a0209cb564` |
| Bold | 700 | EOT | `dist/Vazir-Bold.eot` | 101946 | `8b693dcb57f4b04778df7c81e61e5c5e495570df` | `da725d16741730263da61667d5b902354948e73dc6beed5a21dc3e56c1ae347e` |
| Bold | 700 | WOFF2 | `dist/Vazir-Bold.woff2` | 44272 | `f6789731d49013e1b7c4aaf07ba345b733960061` | `3b2277e82a583c9f91de41aa9e198a14d7ef7f4ccd04828abdd623acd116a88b` |
| Bold | 700 | WOFF | `dist/Vazir-Bold.woff` | 55688 | `a76f3f8f1efe93a230e2a17d7652d342fbff5ebc` | `a36031534021625309645dd204a61b39fefad8635846b8d9fbc84aaae3797f37` |
| Bold | 700 | TTF | `dist/Vazir-Bold.ttf` | 101760 | `9594bf4c608bda39ffefce65815c674373c02fbd` | `26b014151db38eb6a7455c4fceaf1c6c8e58c9c96cd7d1d0abea64288d0b5c18` |

The source stylesheet assigns `font-weight: normal` to Regular and `font-weight: bold` to Bold, with `font-display: swap`. The original site references the same eight filenames at the versioned CDN path `https://cdnjs.cloudflare.com/ajax/libs/vazir-font/30.1.0/`.

## Materialization status

**Source identified:** All eight upstream paths, sizes, and Git blob SHA-1 values are confirmed from the immutable upstream tag tree. The exact OFL 1.1 license text is copied to `migration/licenses/vazir-font-OFL-1.1.txt`.

**Local integration complete:** All eight unchanged font files are vendored under `assets/fonts/vazir/`; sizes, Git blob SHA-1 values, and SHA-256 digests match the pinned upstream commit. The local `font-face.css` preserves Regular/Bold weights, the original EOT/WOFF2/WOFF/TTF fallback order, and `font-display: swap`. `manifest.json` records both faces and every file digest. Two canonical media-asset records and two typed `uses_font_face` relationships connect the local assets to `design_token:font-family.vazir`. All eight external-font migration exceptions are resolved with local-file evidence. The exact OFL 1.1 text is included beside the assets and in `migration/licenses/vazir-font-OFL-1.1.txt`.

## Required completion steps

1. **Complete:** retrieve all eight exact files from the pinned upstream commit.
2. **Complete:** verify byte lengths, Git blob SHA-1 values, and independent SHA-256 digests.
3. **Complete:** vendor unchanged binaries and the OFL 1.1 license text.
4. **Complete:** add a local font-face stylesheet with the original weights and format fallback order.
5. **Complete:** add a deterministic asset-manifest test and canonical media/relationship records. A deterministic fontTools SVGPathPen outline-render test verifies the Persian/Arabic sample and digits in both faces; full browser shaping remains a separate integration check for the consuming renderer.
6. **Complete:** resolve all eight migration exceptions with exact local-file and license evidence.
