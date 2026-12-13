# Missing content-media source path investigation

## Pinned source
- Repository: `phdnews/m`
- Commit: `6584e2c43e3fb81e7c1d1195af5d415eee057870`

## Results

| Missing exact source path | Nearby candidate(s) | Disposition |
|---|---|---|
| `2dd67fca…/1280x1280/تراز-قبولی-دعوت-به-مصاحبه-دکتری.jwebp` | Same stem/dimensions with `.webp`, blob `f60c4f6ff936c6fda380222cbce2c4a8f0a1be6e` | Unresolved; extension differs |
| `628dc425…/500x889/نتایج-دکتری-1401.jpg` | `.webp` blob `39615e1b28d884fc368266e50b795df0dd431b3d`; `.webp.jpg` blob `4c9187e04482d72bb53c2d82c3c51f0247276f33` | Unresolved; neither exact path |
| `afb07567…/1280x1280/نتایج-دکتری-۱۴۰۱-اعلام-شد.webp` | Generic `1280x1280.webp`, blob `4601d4880a557d97226740f80699ff47854b8fe0` | Unresolved; basename differs |

## Decision
All three exact paths are absent from the pinned source tree. The nearby files are recorded as candidates only. None was copied, renamed, or substituted because the pinned evidence does not establish byte identity or the intended source path.

The original 30 URL occurrences remain linked to their exact payload paths and JSON paths in `content-media-unresolved-assets.json`. This preserves the discrepancy rather than silently changing the migration input.
