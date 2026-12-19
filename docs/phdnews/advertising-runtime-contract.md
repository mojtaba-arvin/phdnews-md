# Advertising runtime contract

## Pinned implementation

This contract is derived from the 14 ad component files at source commit `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4` and Build commit `31e75b2f20d89b7b19db34a005246ea83cd8fae3`. The source snapshots remain migration evidence; Gatsby is not a target runtime.

## Placement visibility

- `placement:ap-011` (Ad5, topics archive) is visible only when `pageNumber === 1`.
- `placement:ap-019` (Ad6, topics archive) is visible only when `pageNumber !== 1`.
- `placement:ap-012` (Ad6, content footer) is suppressed when the `noTopicsAd` flag is truthy. An absent flag does not suppress it.
- Any placement whose canonical status is not `active` is never returned by the resolver. In particular, the five disabled/commented placements, including Ad13, remain inactive.

## Navigation behavior

- Ad1, Ad2, and Ad3 link to their source-backed destination plus `#article`. When the current decoded route already equals that destination, the source renders an in-page `#article` anchor and calls `SharpNavigate`; this is navigation, not analytics.
- Ad9, Ad10, and Ad11 omit an individual related-news link when its target equals the current decoded route. The placement itself is not hidden.
- Ad14 changes four internal link targets on the exact source routes recorded in `database/runtime/advertising-placement-rules.json`.
- The generic current-route filter and the Ad14 route overrides are pure functions so they can be tested without Gatsby or a browser.

## Ordering

Each placement retains its source inventory `position` and source call-site locator. Runtime resolution orders placements within a page/component context by the call-site line in the pinned source file, with inventory position as a deterministic tie-breaker. This is intentionally not presented as a global order across different source files or contexts.

## Tracking boundary

No per-ad impression, click, conversion, or analytics instrumentation was found in the 14 pinned ad component files. Ad1–Ad3 have `onClick` handlers only for same-route `SharpNavigate` navigation. The contract therefore records no source-backed per-ad tracking metrics and forbids synthetic totals. This finding is scoped to the ad component files; it does not assert that site-wide analytics elsewhere in the application do not exist.

## Verified test result

The dedicated runtime contract suite contains seven tests and passes in GitHub Actions. The complete repository suite passes 653 tests. The consolidated canonical acceptance report remains `passed_with_documented_exceptions` at 712 record-family records, 314 typed relationships, and 1,026 total canonical records.

## Executable verification

`scripts/resolve_advertising_placements.py` resolves the canonical placement records using the pinned rules. `tests/test_advertising_runtime.py` verifies page-one/page-later behavior, `noTopicsAd`, inactive placements, source ordering, route exclusions, Ad14 overrides, and the tracking boundary.
