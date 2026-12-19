# Advertising canonical record contract

## Pinned source evidence

- Source repository: `p1458/phdnews`
- Source commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Build commit: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`

The source inventory contains 14 ad implementation components and 38 placement records. The independent source reconciliation verifies 29 active component call sites, 33 active placements, five disabled/commented placements, unique contiguous placement IDs, valid component references, and matching implementation source blobs. These counts describe different levels: a component call site is not interchangeable with a placement instance.

## Canonical representation

- Creatives: `database/records/advertising/creatives/`
- Placements: `database/records/advertising/placements/`
- Typed placement-to-creative edges: `database/relationships/advertising/`

Each placement preserves its slot key, source order/position, dimensions when present, page scope, source visibility condition, status, and source provenance. The importer refuses differing overwrites and supports deterministic dry-run, write, and check modes.

HTML creative payloads remain untrusted data. Canonicalization does not execute them or grant them renderer trust.

## Explicit non-inferences and open runtime work

- Ad13's active placement remains unconfirmed; its evidence is retained as unresolved rather than guessed.
- No advertiser identity or campaign record is inferred.
- No impression, click, conversion, or other performance metric is fabricated.
- The canonical records preserve source visibility and ordering inputs; they do not, by themselves, constitute a production ad renderer.
- Renderer-level visibility/order behavior and any source-backed tracking contract still require dedicated implementation and adversarial tests before advertising runtime behavior can be marked complete.

The migration acceptance report is the machine-readable inventory and validation evidence. This document records the interpretation boundary, not a claim that the advertising runtime is complete.
