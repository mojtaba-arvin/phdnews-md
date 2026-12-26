# Content management and consumer release architecture

**Status:** Agreed target architecture; implementation is tracked separately in Issues #266, #325, #326, and #327. This document records product and engineering decisions, not a claim that every described capability is already implemented.

## 1. Product boundary and non-goals

`phdnews-md` is the canonical, durable, renderer-independent content database for PhDNews.

- The canonical records remain UTF-8 Markdown with typed YAML frontmatter, stable IDs, versioned schemas/body grammar, provenance, and typed relationships.
- `database/records/` and `database/relationships/` are the canonical write targets.
- `migration/` and the top-level extraction trees remain evidence/staging inputs; they are not canonical write targets.
- Generated indexes, exports, projections, and build inputs are disposable products of an exact source revision.
- Consumer/build repositories own framework selection, rendering, routing, site generation, deployment, and their polling/scheduling policy.
- No website framework or renderer is selected by this architecture. The database must not acquire a runtime dependency on a specific site framework.

The existing v1 consumer contract is the read-only, renderer-independent interface. It pins an exact `source_commit_sha`, validates declared schema/body-grammar versions and record counts, and produces a deterministic typed projection with a SHA-256 digest. The reference adapter does not write canonical records and does not render HTML.

## 2. Roles and system responsibilities

| Component | Responsibility | Must not do |
|---|---|---|
| Chat | Understand the natural-language editorial request, prepare complete content and metadata, resolve obvious references, and submit a structured request | Directly edit canonical files or bypass the repository workflow |
| GitHub Issue | Human-readable request/history surface, Markdown article preview, request identity, status and result trail | Act as the database or perform validation itself |
| GitHub Actions | Deterministic backend: authorize, parse, validate, resolve references, materialize canonical records, test, create branch/PR, and report results | Execute arbitrary instructions or caller-selected paths/refs |
| Pull Request | Isolated, auditable change set and merge boundary | Require a human review for every routine valid operation |
| Canonical database | Durable source of truth for records and relationships | Contain renderer-specific output or mutable consumer state |
| Consumer/build repository | Discover a published database release, verify it, build and deploy | Consume an unqualified moving `main` head for production |

GitHub Issue is a request transport and audit/history surface, not an HTTP API. The workflow event and strict versioned payload form the backend boundary. A separate HTTP service is not required for the agreed first implementation.

## 3. Content request flow

Target flow:

1. The user asks Chat to create, update, repair, archive, or delete content.
2. Chat prepares the complete editorial result: title, summary, full Markdown body, locale, author, categories, tags, related records, media, SEO metadata, provenance, and other schema-required fields.
3. Chat creates or updates the corresponding GitHub Issue request. The Issue body should render the complete Markdown article for people to read. A machine-readable payload carries the typed operation and canonical fields.
4. The Markdown preview and machine payload must be generated from one canonical request object. They must never be independently authored copies that can drift.
5. A repository-owned GitHub Actions workflow receives the request event and validates the actor, request schema, request ID, payload hash, expected base SHA, operation, record type, and allowed fields.
6. The workflow resolves canonical IDs and references, checks media identity/availability, validates all affected records and relationships, and derives canonical paths itself.
7. It creates an issue-scoped feature branch, applies the change through the guarded canonical CLI, runs the complete test and policy gates, and opens an issue-linked PR.
8. Routine, low-risk, fully validated changes are eligible for automatic merge while all required branch protections and checks remain enforced.
9. The workflow posts a clear result to the Issue and closes a successful tracking Issue when the operation reaches its terminal success state.

The request must not choose a repository, base ref, branch, destination path, arbitrary command, or arbitrary file. Expected-base and optional per-record digests protect against stale writes. Form-based requests also bind request_summary, publication_intent, existing_reference, and reason to their human-readable Issue fields; author, taxonomy, related content, media, sources, SEO, and Markdown body are reconciled to canonical request data. Typed internal links and media references must resolve before branch creation. Retries with the same request ID and identical payload resume the existing branch/PR/result; a changed payload requires a new request ID.

### Current implementation boundary

Issue #266 already tracks deterministic search/export, generic schema-driven create/update for registered record families, typed-reference validation, provenance/identity checks, optimistic concurrency, and clean feature-branch guards. PR #322 adds an owner-gated `content-write:v1` issue-comment contract and workflow, request JSON Schema, idempotency, stale-base rejection, retry/resume, issue-scoped branch and PR creation, and machine-readable result comments.

PR #322 was superseded after its head conflicted with the live main branch. PR #329 is the clean-mainline replacement and is merged. PR #353 is also merged and provides the repository-owned human-facing Issue Form and generated Markdown preview. Issue #327 is closed. PR #353 completed the human-facing Issue Form and generated Markdown preview; final field-by-field form/payload reconciliation, per-link/per-media validation, and end-to-end status/error UX are implemented and covered by repository tests. No owner-only follow-up remains.

## 4. Issue presentation and editorial UX

A content Issue should be readable without requiring the user to understand the internal database schema.

The rendered Issue presentation should include:

- Article title, locale, status, summary, and full Markdown body.
- Author, category, tags, and related articles by readable title, with stable canonical IDs available as machine metadata.
- Images, captions, alt text, media rights/provenance, and validated media references.
- External sources and internal related-content links.
- SEO metadata and publication intent.
- A compact operation/request summary and current processing status.
- Validation results, a linked PR, final merge SHA, and canonical record links.

GitHub renders Markdown syntax in Issue bodies/comments. This is a readable preview, not execution of a website renderer. Internal references should use stable IDs in the machine payload; human-readable links should only be emitted when the canonical target and URL are known. Do not generate guessed URLs or broken links. Media should be embedded only when a valid, accessible asset URL exists; otherwise show a clear pending/unavailable media reference and let the workflow resolve or reject it.

The preview and structured payload are two representations of one request object. A parity test must prove that the rendered content, related references, and media declarations correspond to the data that the backend materializes.

### Human review policy

Human review is not a mandatory step for ordinary operations. Successful schema, reference, media, security, policy, and CI checks are the automated acceptance gate. The PR should auto-merge when those required checks pass and repository protections allow it.

Require explicit high-risk authorization for irreversible physical deletion and similarly destructive actions. A routine create/update/repair must not wait for editorial approval after all automated checks pass. A human-readable preview is for transparency and optional review, not an approval gate.

## 5. Content lifecycle and relationship safety

Operations are classified as:

- `create`: add a new canonical record.
- `update`: modify a record without changing immutable identity/type/provenance fields.
- `repair`: resolve known invalid metadata, links, or relationships.
- `logical_delete` / archive: make a record ineligible for public consumption while retaining its durable record and history.
- `physical_delete`: remove a record only under a separately authorized destructive policy.

Logical deletion should be the default reversible behavior where supported. Physical deletion must inventory all inbound and outbound references, resolve dependencies, preserve required audit/provenance evidence, and fail closed if references remain or the dependency graph is incomplete. Deleting an author, taxonomy term, media asset, or article must never leave dangling typed references.

Relationship updates must be explicit, typed, deterministic, and validated against the full canonical dataset. Update semantics must specify whether a list is replaced or patched; nested-object replacement behavior must be documented. Stale base SHA, expected record digest mismatch, duplicate identity, unknown type, missing reference, and conflicting request ID are terminal validation/conflict conditions, not reasons to partially mutate main.

Issue #326 is closed; safe delete and relationship lifecycle are implemented. PR #329 provides the merged owner-authorized create/update request and PR transport. PR #353 adds the human-facing Issue Form and generated preview. Issue #327 is closed after exact form-field reconciliation and per-link/per-media validation were completed before branch creation.

## 6. Labels and Issue lifecycle

Use a compact, machine-readable label vocabulary. Workflow-owned status labels are updated by automation; users should not have to maintain them manually.

Current repository labels (reconciled against the live label set):

Operation labels:
- `content:create`
- `content:update`
- `content:delete`
- `content:repair`

Entity labels:
- `entity:article`
- `entity:author`
- `entity:media`
- `entity:taxonomy`
- `entity:discussion`
- `entity:relationship`
- `entity:site-config`

Workflow status labels:
- `status:received`
- `status:processing`
- `status:validation-failed`
- `status:ready`
- `status:merged`
- `status:blocked`

The only additional risk label currently present is `risk:high`. The repository does not currently define priority labels, `risk:low`, `risk:medium`, `risk:destructive`, or `approval:required`; do not treat those names as active workflow controls or create synonyms without a demonstrated execution need.

Use existing generic labels such as `documentation`, `enhancement`, and `bug` for engineering backlog Issues. Reconcile definitions before creating labels; do not create duplicate synonyms. An Issue should have one operation label and one workflow-status label. Entity and risk labels are conditional. Only the workflow changes status labels.

Issue #327 is closed; the final label policy, content Issue Forms, field-level Markdown/payload parity, link/media validation, readable status/error reporting, and end-to-end UX are implemented. The operation/entity/status labels above are present in GitHub; no additional label or owner-only work remains.

## 7. Automated validation and status reporting

Validation should cover:

- Request envelope, schema version, actor authorization, and operation allowlist.
- Request ID uniqueness, canonical payload hash, expected main SHA, and per-record optimistic concurrency where available.
- Stable identity, record type, schema version, body grammar, provenance, duplicate IDs, and canonical destination derivation.
- Typed relationship integrity, reference uniqueness, cycles/dependency rules where applicable, and full affected-record validation.
- Media identity, rights/provenance metadata, accessible asset reference, and required media metadata.
- Deterministic serialization, generated indexes/exports, full test suite, branch naming, commit messages, and repository policy.
- PR checks on the exact final head SHA, including explicit dispatch where GitHub's `GITHUB_TOKEN` event semantics would otherwise suppress a required workflow.

User-facing states should be concise and truthful: `received`, `validating`, `materializing`, `testing`, `PR opened`, `merging`, `completed`, `validation failed`, `conflict`, or `blocked`. Errors should identify the affected field/record/reference and a practical next action, not expose only internal error codes. A retry should resume a verified request rather than create duplicate content or PRs.

## 8. Consumer release contract

A consumer must build a formally published database release, not whatever happens to be the newest commit on `main`.

### Immutable release snapshot

Each published snapshot is bound to one exact canonical source commit and includes:

- Unique release ID and database/content revision.
- Full `source_commit_sha`.
- Export contract, schema, and body-grammar versions.
- Record-family counts and publication eligibility summary.
- Validation results and generator version.
- Artifact location, byte size where useful, and SHA-256 digest.
- Publication timestamp and status.

A versioned manifest is the machine-readable identity of the snapshot. Database version, export-contract version, and individual schema versions are separate concepts; changing content does not automatically imply a schema-contract change.

Published artifacts are immutable. Rebuilding the same exact source revision and generator/contract versions must produce byte-identical output and the same digest. Never replace an artifact behind an existing release ID.

### Release channels

Expose explicit channel pointers:

- `production`: latest validated and promoted release eligible for public site builds.
- `preview`: validated candidate releases for preview/testing consumers.
- `rollback`: last known-good release identity retained for rapid recovery.

Channel files are small mutable pointers to immutable release identities. Promotion changes the pointer atomically; it does not mutate a release. Rollback moves the channel pointer to an earlier verified release and retains the failed release and its evidence for diagnosis.

### Promotion gates

A candidate may be promoted only after:

1. Canonical database validation on the exact source SHA.
2. Schema, body-grammar, typed-reference, and media integrity checks.
3. Deterministic export generation and count verification.
4. Manifest schema validation and artifact SHA-256 verification.
5. Consumer contract compatibility checks.
6. Publication eligibility filtering; Draft and otherwise non-publishable records must not leak into public exports.

A successful schema test alone does not mean editorial content is publishable. Content lifecycle state and release publication eligibility are separate from schema validity.

### Consumer behavior

A consumer-owned scheduled workflow may poll the `production` channel (for example hourly). The consumer then:

1. Resolves the channel to one immutable release ID.
2. Fetches and validates its manifest.
3. Confirms supported contract/schema/body-grammar versions.
4. Downloads the exact snapshot and verifies its SHA-256 digest and source SHA.
5. Builds from that snapshot, not from a moving branch.
6. Deploys only after the build succeeds.
7. Preserves the currently deployed site if download, compatibility, integrity, or build checks fail.
8. Records the release ID, source SHA, manifest, and build/deployment result.

Scheduling and rendering remain consumer-owned. The database publishes releases and channel pointers; it does not choose a framework, run the consumer's site build, or deploy the consumer's site.

Issue #325 owns the implementation of immutable snapshots, manifest schema, channels, promotion, rollback, and conformance tests.

## 9. GitHub-native implementation building blocks

Use repository-native capabilities where possible:

- Issues and Issue Forms for requests and human-readable Markdown previews.
- Issue comments for the current strict request transport and corrections/retries.
- GitHub Actions events and reusable workflows for deterministic orchestration.
- `GITHUB_TOKEN` with least-privilege job permissions; no arbitrary PAT or external runner is required by the current PR #322 design.
- Concurrency groups and request IDs for serialization and idempotency.
- Branches and Pull Requests for isolated canonical mutations.
- Required checks, rulesets, and Auto-merge for protected automated delivery.
- Actions job summaries and Issue result comments for clear feedback.
- Artifacts and Releases for immutable exported snapshots and versioned manifests.
- Git history and exact SHA references for provenance, reproducibility, and rollback.

Do not weaken branch protection to make automation pass. Keep write permissions limited to the exact workflow job that performs the guarded content write.

## 10. Delivery map and current status (reconciled 2026-12-26)

| Work | Tracking | Status at authoring |
|---|---|---|
| Canonical records, schemas, typed relationships, search, pinned export, generic create/update | #266 and merged PRs #298, #320, #321 | Complete; schema-driven writes, search/export, optimistic concurrency, and integration tests are implemented. |
| Issue-linked owner-authorized create/update request and PR transport | #266, PR #322, PR #329 | Complete; PR #329 merged, PR #322 superseded, and the final Issue #327 form/payload gates are closed. |
| Consolidated architecture and decision record | #324 | This document |
| Immutable release snapshots, manifest, channels, promotion, rollback | #325 | Implemented; immutable manifests, channel pointers, promotion, and rollback are covered by the merged release workflow. |
| Logical/physical delete and relationship lifecycle | #326 | Implemented; safe deletion and relationship lifecycle are covered by merged workflows and tests. |
| Content Issue UX, Markdown/payload parity, labels, forms, status/error experience | #327 | Implemented; PR #353 merged and Issue #327 closed after final field parity, per-link/media validation, and status/error UX. |

Issue #266 is closed; searchable export and controlled write acceptance are complete. Issues #325, #326, and #327 are also closed after their separate release, delete-lifecycle, and content-UX outcomes were implemented.

## 11. Explicit non-goals

- Choosing a website framework, renderer, or site repository.
- Making the Markdown Issue preview itself the canonical database.
- Allowing Chat/agents to edit canonical files directly.
- Requiring human approval for every routine content operation.
- Treating a latest-`main` checkout as a production release.
- Silently resolving unknown media, identities, or relationships by guessing.
- Treating schema validity as proof that a Draft article is eligible for public publication.


## Immutable database releases

The release and channel behavior is specified in [database-release-contract-v1.md](database-release-contract-v1.md). Consumers resolve `preview` or `production` through the `database-channels` branch, then verify the exact immutable release manifest and artifact digest. The database repository publishes validated data; consumer repositories own their build schedule and deployment.
