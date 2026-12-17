# Content-media missing-path investigation (reconciled)

## Pinned source and destination evidence

- Source: `phdnews/m@6584e2c43e3fb81e7c1d1195af5d415eee057870`.
- Destination verification commit: `mojtaba-arvin/phdnews-md@47b2098ef3078f1ac7bbafbe63d8558f9b1949cd`.
- The source commit is the current `main` branch commit of the correct public source repository. The three exact missing paths are absent from its complete, non-truncated Git tree.
- The previous note about a same-stem `.webp` for the first item and a generic `1280x1280.webp` for the third was not supported by the exact tree paths; this document supersedes that candidate list.

## Verified same-identity alternate renditions

| Missing exact path | Verified fallback | Occurrences | Source/destination blob SHA |
|---|---|---:|---|
| `2dd67fca…/1280x1280/تراز-قبولی-دعوت-به-مصاحبه-دکتری.jwebp` | Same UUID, dimensions and stem, `.jpg` | 3 | `5a34692891260057f6147fab5e2053e746fc976d` |
| `628dc425…/500x889/نتایج-دکتری-1401.jpg` | Same UUID, dimensions and stem, `.webp` | 14 | `39615e1b28d884fc368266e50b795df0dd431b3d` |
| `afb07567…/1280x1280/نتایج-دکتری-۱۴۰۱-اعلام-شد.webp` | Same UUID, dimensions and stem, `.jpg` | 13 | `3fc41145611b0a3c64729322d2a6515403baaa58` |

For each fallback, the exact source Git blob SHA equals the destination Git blob SHA. The fallback is constrained to the same media UUID, rendition directory, and basename stem; no visually similar or cross-identity asset is used.

## Disposition

- The three original source paths remain absent; **zero exact missing variants were recovered**.
- Two missing WebP-like variants have same-size JPEG fallbacks usable across browsers.
- The missing 500×889 JPEG has only a same-size WebP fallback. Browsers without WebP support still lack a verified same-size JPEG fallback; this remains an explicit incomplete condition.
- Do not rename a sibling file to impersonate the missing original or claim the sibling has the missing file's digest.
- The machine-readable fallback map and validator are in `content-media-format-fallbacks.json` and `scripts/validate_content_media_fallbacks.py`.

## Remaining verification

Run `make media-fallback-validate` and the renderer/MIME tests on a complete checkout. This static source/destination Git-tree evidence does not claim browser rendering has been executed.
