# Content-media reverse validation

## Pinned trees
- Source: `phdnews/m@6584e2c43e3fb81e7c1d1195af5d415eee057870`
- Source Git tree: `6584e2c43e3fb81e7c1d1195af5d415eee057870`
- Destination: `mojtaba-arvin/phdnews-md@d6ff5d52831ff9698dc1493540b762f80d904941`
- Destination Git tree: `d6ff5d52831ff9698dc1493540b762f80d904941`

## Results
- Exact source paths in copy plan: 274
- Newly copied binaries: 266
- Binaries already present before copy: 8
- Source Git blob SHA matches: 274/274
- Destination Git blob SHA matches: 274/274
- Mismatches: 0
- Planned binaries remaining: 0
- Exact source-path exceptions: 3 (30 URL occurrences)

## Method and boundary
Compared the pinned source and destination Git trees. Every exact path in the 274-entry copy plan resolves to its recorded source blob SHA in the source tree and to the same SHA at its destination path. This is Git object/tree read-back validation; it does not claim an independent byte download from the CDN.

The three missing exact source paths remain unresolved. Sibling renditions, alternate extensions, and generic basenames were not substituted.

GitHub Actions remain intentionally disabled by repository owner; this validation uses immutable Git tree/blob evidence.
