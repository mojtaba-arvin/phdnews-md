# Immutable database release and channel contract v1

## Purpose

Consumers must resolve a published channel to one immutable, validated database snapshot. They must never follow `main`, infer the latest commit, or build from an unpinned checkout.

## Release identity and artifacts

- A release is identified by `phdnews-db-<full-source-commit-sha>`; its GitHub Release tag is `db-<full-source-commit-sha>`.
- The release contains exactly two assets: `phdnews-database.json` and `manifest.json`.
- The snapshot and manifest are deterministic for the same source commit, publication policy, and consumer contract.
- The manifest binds the full source commit SHA, schema/export/consumer/publication-policy versions, counts, publication eligibility, artifact size, and SHA-256 digest. Its structure is validated against `schemas/phdnews/database-release-manifest-v1.schema.json`; see [the example manifest](examples/database-release-manifest-v1.example.json).
- A release tag is never reused for different bytes. The workflow verifies an existing tag byte-for-byte and refuses to overwrite a mismatch.
- Repository-level GitHub immutable releases must be enabled. The publisher attaches both assets to a draft before publishing (the `gh release create` asset-upload flow), then reads back the Release API `immutable` field and fails before channel promotion unless it is `true`.
- Existing releases published before immutable releases were enabled remain mutable unless republished. The currently active pre-setting snapshot is tracked separately in [Issue #340](https://github.com/mojtaba-arvin/phdnews-md/issues/340); its tag is protected by the `db-*` tag ruleset while that migration is assessed.
- Consumers must verify both manifest and artifact digests, the exact source SHA, and schema compatibility before building.

## Public publication policy

- Article records are included only when `status: published`.
- Discussion entries are included only when `moderation_status` is `approved`, `published`, or `public`.
- Records with a non-public lifecycle status are excluded. Migration-only records are always excluded.
- Media assets are included only when `rights.permission_status` is `verified` or `not_applicable`; missing, unknown, and restricted rights are excluded. A content record that references an excluded media asset is also excluded.
- Typed relationships are included only when every declared endpoint resolves to a record included in the same public snapshot.
- The policy is versioned at `schemas/phdnews/publication-policy-v1.json`. A policy change requires a version change, fixtures, and compatibility review.
- Draft and non-publishable records are not placed in either public channel's artifact. Preview is a channel, not a way to expose private or draft content.
- A production channel cannot be promoted unless at least one published article is eligible. Until then, an existing production pointer remains unchanged.

## Channels

The `database-channels` branch contains the mutable pointer files (its initial commit is based on the source revision; consumers must read only the `channels/` paths):

- `channels/preview.json`
- `channels/production.json`

A pointer identifies the release tag/ID, exact source SHA, artifact URL and SHA-256, and manifest URL and SHA-256. Its structure is validated against `schemas/phdnews/database-channel-v1.schema.json`; see [the example pointer](examples/database-channel-v1.example.json). Updating a pointer is an atomic Git commit on the channel branch; it never mutates a release asset. Workflow concurrency serializes channel updates.

Protect `database-channels` with a repository ruleset: disallow force-push and deletion, and restrict writes to the repository release workflow's trusted GitHub Actions identity and administrators. Consumers should read channel files from the raw branch, then download the exact release assets they name.

## Promotion, rollback, and consumers

- Pushes to `main` run canonical validation, the full repository suite, consumer conformance tests, release-policy tests, and deterministic snapshot generation.
- A successful run creates or byte-verifies the SHA-addressed GitHub Release, requires the Release API to report `immutable: true`, then updates `preview` and updates `production` only when production eligibility is true.
- Manual `promote` and `rollback` operations require an existing `db-<sha>` release, verify both assets, require the source commit to be an ancestor of current `main`, and enforce production eligibility.
- Rollback changes only a channel pointer to a previously validated immutable release. It does not rebuild or mutate the old release.
- A consumer owns its own schedule (for example, hourly). It resolves the channel pointer at build start, pins the resulting release identity for that build, verifies digests and supported schema versions, and builds only that snapshot.
- If a consumer build or deployment fails, it keeps the currently deployed site. The database release and channel pointer are not rewritten as a side effect of a consumer failure.

## Commands

```bash
make release-test
make release-build RELEASE_SOURCE_SHA="$(git rev-parse HEAD)"
make release-verify
```

The build command requires a clean checkout and exact source SHA. It validates the complete canonical database before producing a public, publication-filtered export.

## Scope boundary

This repository publishes data and release metadata. It does not choose a site framework, run a downstream website build, schedule consumer deployments, or decide the consumer's hosting provider.
