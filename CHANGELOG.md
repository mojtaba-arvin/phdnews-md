# Changelog

All notable user-visible changes to GitHub Repository Bootstrap are recorded here. Entries describe impact and compatibility, not just implementation activity.

## [Unreleased]

## [1.1.4] - 2026-12-27

### Fixed
- Verify initialization permission and dispatch evidence against correlated Gateway results, exact App identity, and terminal workflow context.
- Honor each consumer's branch naming policy for Template Update branches and bind validator evidence into the update plan.
- Preserve the 15-minute permission freshness window and exact actor, request, target, and SHA checks.

### Compatibility
- Preserve manifest schema v2, Gateway request protocol v1, and Task-v1; register the stable Bootstrap 1.1.4 and Gateway child 0.4.0 pair while retaining compatible historical pairs.

## [0.1.0-dev.19] - 2026-12-12

### Fixed
- Register the immutable Gateway dev32 capability base so composite updates can safely recognize consumers on that exact Gateway ref.
- Preserve the required-operation-routing marker block during capability reconciliation and fail closed on malformed marker pairs.

### Changed
- Advance the embedded Gateway child pin to the verified dev39 source commit.
- Treat supported component combinations as explicit version pairs, retaining historical pairs only when their public contract tuple remains compatible.

### Documentation
- Define the source-snapshot versus release-commit distinction, the complete tag/Release procedure, and the stable-channel gate.
