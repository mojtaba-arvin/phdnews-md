# Content-media missing-path investigation (reconciled)

## Pinned source and current destination evidence

- Source repository: `phdnews/m`.
- Source commit: `6584e2c43e3fb81e7c1d1195af5d415eee057870`.
- Source Git tree: `159c80f5c743a4937675f704b4945e605efddccd` (complete, non-truncated).
- Destination repository: `mojtaba-arvin/phdnews-md`.
- Destination verification commit: `bf89df6688ef8a61dba423e38d071bba002185d4`.
- Destination Git tree: `5afd6f3a5bb76b28b16e16d30e06d96c4b8c2c87` (complete, non-truncated).

The 274 exact source paths in the binary copy plan were rechecked against both trees. All 274 source blob SHAs and all 274 destination blob SHAs match the pinned plan, with zero missing paths or mismatches among those copied assets.

## Three missing exact paths and verified alternate renditions

| Missing exact path | Verified same-identity fallback | Occurrences | Browser coverage | Source/destination blob SHA |
|---|---|---:|---|---|
| `2dd67fca…/1280x1280/تراز-قبولی-دعوت-به-مصاحبه-دکتری.jwebp` | `2dd67fca…/1280x1280/تراز-قبولی-دعوت-به-مصاحبه-دکتری.jpg` | 3 | All browsers | `5a34692891260057f6147fab5e2053e746fc976d` |
| `628dc425…/500x889/نتایج-دکتری-1401.jpg` | `628dc425…/500x889/نتایج-دکتری-1401.webp` | 14 | WebP-capable browsers only | `39615e1b28d884fc368266e50b795df0dd431b3d` |
| `afb07567…/1280x1280/نتایج-دکتری-۱۴۰۱-اعلام-شد.webp` | `afb07567…/1280x1280/نتایج-دکتری-۱۴۰۱-اعلام-شد.jpg` | 13 | All browsers | `3fc41145611b0a3c64729322d2a6515403baaa58` |

For each fallback, the source Git tree contains the exact alternate path and its blob SHA equals the destination Git blob SHA. Each fallback retains the same media UUID, exact rendition directory, and basename stem. No visually similar, generic-basename, or cross-identity asset is substituted.

## Disposition and browser boundary

- The three original requested source paths remain absent; zero exact missing variants were recovered.
- All 30 URL occurrences map to a verified same-identity alternate rendition.
- Two JPEG fallbacks cover 16 occurrences across browsers.
- One WebP-only fallback covers 14 occurrences. Browsers without WebP support still have no verified same-size JPEG rendition; the renderer must return an explicit unsupported-browser result rather than silently substitute a different rendition.
- The fallback is not claimed to be byte-identical to the missing variant. The source and destination SHA equality proves that the selected alternate file was copied exactly.
- The 274 exact path/SHA matches remain unchanged.

## Rendering and MIME verification

`tools/migration/render_content_media.py` resolves exact assets or the three explicitly approved fallbacks, checks JPEG/WebP magic bytes against file extensions, verifies destination Git blob SHAs, and refuses WebP when the caller declares a non-WebP browser. The focused tests cover supported formats, missing files, MIME mismatches, same-identity fallback, cross-identity rejection, rendition mismatch, and browser coverage.

The machine-readable evidence is in `content-media-format-fallbacks.json`, `content-media-unresolved-assets.json`, `content-media-reverse-validation.json`, and `content-media-render-validation.json`.
