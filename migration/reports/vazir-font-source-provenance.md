# Vazir font source provenance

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

| Face | Weight | Format | Upstream path | Size (bytes) | Git blob SHA-1 |
|---|---:|---|---|---:|---|
| Regular | 400 | EOT | `dist/Vazir-Regular.eot` | 100434 | `1359456073c9ba1038c848bbc3f8fafd1653ec93` |
| Regular | 400 | WOFF2 | `dist/Vazir-Regular.woff2` | 43440 | `cb95c4f20e8b86eb9aa66b1e53f4e02b409872c7` |
| Regular | 400 | WOFF | `dist/Vazir-Regular.woff` | 54684 | `c397650b0b1dc4ade53768460a8fc6ba0898aa7b` |
| Regular | 400 | TTF | `dist/Vazir-Regular.ttf` | 100236 | `7fd8033aecca4c5946ebd91bd3ac8af380839be4` |
| Bold | 700 | EOT | `dist/Vazir-Bold.eot` | 101946 | `8b693dcb57f4b04778df7c81e61e5c5e495570df` |
| Bold | 700 | WOFF2 | `dist/Vazir-Bold.woff2` | 44272 | `f6789731d49013e1b7c4aaf07ba345b733960061` |
| Bold | 700 | WOFF | `dist/Vazir-Bold.woff` | 55688 | `a76f3f8f1efe93a230e2a17d7652d342fbff5ebc` |
| Bold | 700 | TTF | `dist/Vazir-Bold.ttf` | 101760 | `9594bf4c608bda39ffefce65815c674373c02fbd` |

The source stylesheet assigns `font-weight: normal` to Regular and `font-weight: bold` to Bold, with `font-display: swap`. The original site references the same eight filenames at the versioned CDN path `https://cdnjs.cloudflare.com/ajax/libs/vazir-font/30.1.0/`.

## Materialization status

**Source identified:** All eight upstream paths, sizes, and Git blob SHA-1 values are confirmed from the immutable upstream tag tree. The exact OFL 1.1 license text is copied to `migration/licenses/vazir-font-OFL-1.1.txt`.

**Binary files not yet vendored:** No binary was copied, no local SHA-256 digest was computed, and no local font-face URL was changed. Do not mark the eight existing migration exceptions resolved until the original bytes are materialized and independently hashed. A binary-capable transfer path is still required.

## Required completion steps

1. Retrieve the eight exact files from the pinned upstream tag using a binary-capable transfer path.
2. Verify each retrieved file's byte length and SHA-256; also verify its Git blob SHA-1 against the values above.
3. Vendor the unchanged binaries and the OFL 1.1 license text into the repository.
4. Update the font-face stylesheet to use local paths while preserving the original face weights and format fallback order.
5. Add a deterministic asset-manifest test and a browser/render check for Persian/Arabic glyph coverage.
6. Close the eight migration exceptions only after the binary and rendering evidence is committed.
