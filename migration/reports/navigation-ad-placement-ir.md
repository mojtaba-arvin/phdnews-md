# Structured navigation and ad-placement IR

## Source pins
- Gatsby source: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Public Build: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`

## Navigation
- Top navigation: 6 active ordered items; 3 commented-out candidates retained as inactive.
- Footer: 6 active content groups and their known nested disclosure links; 4 inactive/commented groups preserved separately.
- Top navigation controls: home/back/refresh/menu/options/share/copy-link behaviors captured.
- Footer actions: back-to-top, 1920×450 banner image pair, PWA help/install, Instagram/Twitter, subscription modal, intersection-triggered logo, legal notice.
- NavItem route/anchor matching, active-class, title fallback and icon-class behavior captured from the implementation contract.
- Responsive breakpoints recorded as source evidence, not browser-verified.

## Advertising components and placements
- 14 implementations classified by actual semantics; these are not all commercial ad units.
- 33 active call-site placements recorded across home, article, discussion, category and topic archive contexts.
- 5 inactive/commented call sites recorded separately.
- Ad13 has no confirmed active placement; its target remains unresolved.
- Conditional wrappers retained for page 1 vs later topic archive pages, `noTopicsAd`, route-aware navigation suppression and sidebar variants.

## Deterministic integrity checks
- Top menu active item order is contiguous: 1..6.
- Active footer group order is contiguous: 1..6.
- Placement IDs are unique and contiguous; active/inactive states are explicit.
- Every placement references one of Ad1..Ad14.
- Every implementation has a unique source blob and semantic role.

## Evidence boundary and follow-up
This is structured static-source IR, not proof of deployed rendering. The complete footer JSX has additional inline NavItem tuples and responsive markup that still require exhaustive extraction; the structured footer currently captures the active primary groups and known nested links. Browser viewport checks, destination resolution against all route paths, service-worker internals, remote media byte downloads/hashes and runtime provider/API behavior remain open. No database IDs or delivery/impression metrics are inferred.
