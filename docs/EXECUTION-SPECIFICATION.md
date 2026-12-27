# Project Execution Specification

> Status: DRAFT
> Specification version: 1.0
> Last reviewed: 2026-12-27
> Product owner: OPEN — repository maintainership is visible, but a separate product decision-maker/editorial owner is not documented.
> Primary industry: Digital publishing / news content; regulatory jurisdiction OPEN.
> Product type: Git-native, renderer-independent content database and data product.
>
> This is an evidence-grounded product/engineering contract, not evidence that every downstream deployment is production-ready. OPEN markers identify decisions for which the repository does not contain authoritative evidence.

## 1. Executive Summary

- **Product:** PhDNews Markdown Database.
- **Problem:** editorial and presentation data must remain durable, traceable, and usable independently of a website framework, legacy extraction tree, or individual renderer.
- **Target outcome:** one canonical, validated, versioned dataset with stable IDs, explicit relationships, immutable release snapshots, a pinned read-only consumer contract, and a controlled issue-linked write path.
- **Current stage:** core database operations and consumer/release contracts are implemented. The accepted baseline contains 1,043 typed records (717 record-family records and 326 relationships), 80 media assets, and 268 taxonomy terms. The latest committed acceptance report is the authority for test count and exact source/build provenance; its status is passed_with_documented_exceptions.
- **Evidence/source:** README, database/README, database/ENTITY-MODEL.md, database/STORAGE-CONTRACT.md, migration/reports/database-acceptance.json, docs/phdnews/database-work-plan.md, docs/phdnews/consumer-contract-v1.md, docs/phdnews/database-release-contract-v1.md, and docs/phdnews/content-write-operations.md.

## 2. Problem, Users, and Customers

### 2.1 Problem statement

A content source tied to one framework or extraction format is difficult to validate, reconcile, reproduce, and consume from multiple renderers. PhDNews needs a stable content boundary that preserves editorial data and provenance while allowing downstream builds to evolve independently.

### 2.2 Customer, buyer, decision-maker, operator, and end-user roles

- Product owner / buyer / budget owner: OPEN; no commercial customer or buyer model is documented.
- Repository operator: repository maintainers using GitHub, Git, Python tooling, and GitHub Actions.
- Content author/editor: supported as a workflow role, but the exact editorial organization, approval matrix, and delegated permissions are OPEN.
- Consumer/build engineer: downstream maintainers who pin and verify database snapshots.
- End user: reader of the downstream PhDNews publication; this repository does not directly serve the reader-facing interface.

### 2.3 Current workflow and alternatives

Current content changes are proposed through GitHub Issues and pull requests. The content-write-v1 workflow validates a request against an expected base SHA and opens an isolated PR. A separate content-request lifecycle workflow enables native auto-merge only after required checks pass for the exact final head, reads back the merge SHA, posts the terminal result, and then closes the source Issue.

Consumers read an exact database snapshot through consumer contract v1. The repository does not provide a CMS UI or hosted content API. Alternatives include a traditional CMS, a headless CMS/API, a relational database, or framework-specific content directories; the repository chooses Git-native records and immutable snapshots for provenance and reviewability. No comparative market study is documented.

### 2.4 Evidence of need and validation status

Evidence includes the preserved source extraction, 1,043 typed canonical records, 326 explicit relationships, schema/reference validation, deterministic export, issue-linked write operations, and a versioned read-only consumer/release contract. External customer interviews, adoption metrics, reader research, and willingness-to-pay validation are OPEN.

### 2.5 Assumptions and open questions

- PhDNews is the editorial/publication context; the exact audience segments and editorial operating model are OPEN.
- Public GitHub visibility does not prove that all imported source content and media are legally redistributable.
- Downstream renderer deployments are separate products/operations and must provide their own availability, accessibility, and support evidence.
- A stable numeric source identity for all authors is not currently available from the pinned source projection.

## 3. Product Definition and Value

### 3.1 Product category and form

A Git-native structured content database, delivered as a public repository of Markdown records, typed relationships, schemas, migration evidence, validation tooling, and immutable release artifacts.

### 3.2 Value proposition and differentiators

- Canonical content is independent of Gatsby or another renderer.
- Stable IDs and typed relationships make identity and graph integrity explicit.
- Source provenance and exceptions remain reviewable.
- Deterministic exports bind consumer inputs to an exact commit.
- Read-only consumers and issue-linked writes separate data ownership from presentation/runtime concerns.

### 3.3 Why this product instead of existing alternatives

A CMS or hosted headless API may provide richer editorial UX and managed operations, but those capabilities are not the repository's current product. A framework-specific content directory couples content to a renderer. The Git-native approach prioritizes immutable history, explicit schemas, reproducible builds, and reviewable changes. The trade-offs are a less polished authoring interface, GitHub platform dependency, and explicit responsibility for source rights, privacy, and downstream deployment.

### 3.4 Delivery and deployment model

The product is delivered through the GitHub repository, its schemas and scripts, immutable database release artifacts, and channel pointers. Consumers pin and verify a release or exact commit, then build/deploy their own renderer. No hosted database service or always-on API is documented.

### 3.5 Business / sustainability model

OPEN. No pricing, paid support, service operator, commercial entity, or revenue model is documented. The repository carries an MIT license; imported content and media rights remain subject to record-level evidence and publication policy.

## 4. Scope and Boundaries

### 4.1 In scope

- Canonical Markdown records and typed relationships.
- Versioned schemas, YAML/Markdown parsing, identity and reference validation.
- Source inventories, immutable migration evidence, mappings, reconciliation, and explicit exceptions.
- Deterministic indexes, exports, consumer projections, and acceptance reports.
- Issue-linked content create/update requests with optimistic concurrency and PR-based governance.
- Immutable release artifacts, manifests, checksums, and preview/production channel pointers.
- A versioned, read-only consumer contract.

### 4.2 Explicitly out of scope

- A hosted CMS/editorial user interface or public content API.
- Gatsby, Fastfeed, Astra, or another website renderer as the canonical runtime.
- Downstream website hosting, uptime, SEO outcomes, audience analytics, or advertising impression/click telemetry.
- Guessing author IDs, joining people by display name, or inventing missing source values.
- Direct writes to main, silent template synchronization, or consumer write-back.
- Unverified legal, privacy, regulatory, or production-readiness claims.

### 4.3 Initial usable release boundary

The usable boundary is the validated canonical database, deterministic validation/export, the pinned read-only consumer contract v1, immutable release/manifest verification, channel pointers, and the controlled content-write-v1 PR workflow. This boundary does not assert that every source identity or downstream production performance gate is closed.

### 4.4 Future extensions (not release commitments)

Additional renderer adapters, verified author identity projection, broader source reconciliation, natural warm incremental performance evidence, and richer editorial workflows may be considered after their owners, evidence, and acceptance criteria are defined.

## 5. Use Cases and User Workflows

1. **Read a pinned snapshot.** Actor: consumer engineer. Trigger: a build selects a database release or SHA. Preconditions: release/manifest are available. Flow: download the artifact, verify its checksum and source SHA, validate the contract, then create a renderer-specific projection. Errors: reject mismatched SHA, digest, schema, or unsupported media contract. Result: a reproducible read-only input. Measure: exact source SHA and digest match.
2. **Create or update a content record.** Actor: authorized content maintainer. Trigger: a content-write-v1 Issue. Preconditions: valid request, authorized actor, current expected base SHA. Flow: parse and validate the request, check references and concurrency, create an isolated branch/PR, run required checks, enable native auto-merge for the exact validated head, read back merge SHA, post result, then close the Issue. Errors: stale base, invalid schema, duplicate request, conflict, failed check, or pending merge remains non-terminal. Result: auditable change or explicit failure state.
3. **Reconcile source data.** Actor: migration maintainer. Trigger: a new pinned source snapshot or a documented discrepancy. Flow: inventory source, preserve immutable evidence, apply explicit mappings, validate stable identity and references, and record accepted/rejected/ambiguous outcomes. Errors: unresolved identities or rights remain exceptions. Result: traceable canonical changes without inferred data.
4. **Publish a database release.** Actor: release maintainer/workflow. Trigger: an approved database revision. Flow: build from exact SHA, generate artifact and manifest, verify deterministic output and checksums, publish immutable release, then update the appropriate channel pointer. Errors: mismatch or failed validation prevents promotion. Result: immutable, verifiable consumer input.
5. **Promote or roll back a consumer channel.** Actor: authorized release maintainer. Trigger: preview or production promotion. Preconditions: eligible release and verified manifest. Flow: update the channel pointer to an existing immutable release; rollback points to a previously validated release. Result: consumers resolve a stable version without mutating canonical records.

## 6. Functional Requirements

| ID | Requirement / user outcome | Priority | Acceptance criteria | Evidence |
|---|---|---|---|---|
| FR-001 | Store canonical entities as stable Markdown records. | P0 | Each record has a stable type-prefixed ID, valid schema, and deterministic serialization. | database/ENTITY-MODEL.md; database/STORAGE-CONTRACT.md |
| FR-002 | Represent relationships explicitly. | P0 | Every internal reference resolves exactly once to the expected type; invalid edges fail validation. | acceptance report; relationship schemas |
| FR-003 | Preserve provenance and unresolved source data. | P0 | Source revision/locator and reconciliation status are retained; missing IDs are not inferred. | migration reports; Issue #427 |
| FR-004 | Validate and export an exact database revision. | P0 | Export requires the checked-out SHA and produces deterministic JSON plus schema/body-grammar versions. | scripts/phdnews_content.py; release tests |
| FR-005 | Support controlled content writes. | P0 | Issue-linked request pins base SHA, validates schema/references, creates PR, and never writes directly to main. | content-write-v1; content request lifecycle |
| FR-006 | Distribute immutable snapshots. | P0 | Release manifest binds source SHA and artifact digest; verification rejects mismatches. | database release contract v1 |
| FR-007 | Provide a read-only consumer boundary. | P0 | Consumer reads supported schema versions and does not write to the source database or migration manifest. | consumer contract v1 |
| FR-008 | Enforce public-release eligibility. | P0 | Lifecycle, moderation, and media-rights requirements are checked before public release. | release contract and publication policy |

## 7. Non-Functional Requirements

| ID | Quality attribute | Target / threshold | Measurement method | Status |
|---|---|---|---|---|
| NFR-001 | Data integrity | Zero schema, dangling-reference, and body-link errors for an accepted snapshot. | Canonical acceptance report and full test suite. | VERIFIED for the reported snapshot; exceptions remain documented. |
| NFR-002 | Reproducibility | Same pinned source SHA produces byte-identical canonical export/artifacts. | Deterministic rebuild and digest comparison. | IMPLEMENTED / VERIFIED by covered tests. |
| NFR-003 | Concurrency safety | Stale base or changed PR head must not merge as success. | Expected-SHA checks and lifecycle tests. | IMPLEMENTED / VERIFIED. |
| NFR-004 | Performance | 60-second p95 objective for warm incremental Pages deployments; 20 qualifying samples required. | Natural cache-hit incremental deployments, nearest-rank p95. | OPEN; 0/20 samples in Issue #392. |
| NFR-005 | Availability and support | Service SLA and support response target. | Production consumer monitoring and support records. | OPEN; no hosted service SLA documented. |
| NFR-006 | Accessibility | Applicable downstream UI meets its published accessibility target. | Consumer-specific accessibility audit. | OPEN; reader-facing UI is outside this repository. |
| NFR-007 | Scalability | Dataset growth and build-time thresholds. | Measured production dataset/build profiles. | OPEN; no scale target documented. |
| NFR-008 | Security and privacy | Least privilege, owner-gated writes, no arbitrary path writes, explicit rights/privacy controls. | Workflow tests, permissions read-back, and specialist review. | Partially VERIFIED for write controls; full privacy/legal review OPEN. |

## 8. Domain Rules and Edge Cases

- Record IDs are immutable, opaque, type-prefixed identifiers. Titles, slugs, URLs, legacy keys, and display names are not primary keys.
- Internal references must resolve to exactly one record of the expected type. Ambiguous, dangling, or wrong-type references fail validation.
- Source provenance records immutable source revision/snapshot and extraction/mapping evidence. Unknown source values remain unknown.
- The accepted author-identity exception tracked by Issue #427 must not be resolved through name matching or guessed numeric IDs.
- Media records use the versioned media schema. Canonical records contain no local filesystem locators; local build inputs and historical source paths remain in migration-only manifests.
- Public release eligibility follows record lifecycle, moderation, and media-rights policy. Draft or unapproved discussion content is not made public merely because it validates structurally.
- Content writes use an expected base SHA and, where supplied, an expected record digest. A changed base/head is stale or conflicting, not success.
- The content writer uses logical archive semantics; physical deletion and inbound-reference removal are separately gated.
- Generated indexes/reports are derived outputs and must be reproducible. The protected database-channels branch stores channel pointers and is not a feature branch.
- Partial failures remain visible. PR_OPENED and MERGE_PENDING are non-terminal; an Issue closes only after merged-state read-back, merge SHA, and terminal result posting.

## 9. Data and Information Contracts

- **Sources:** migration reports record the pinned source repository, source revision, build revision, extraction, and mapping evidence. The exact authoritative source owner and redistribution permissions for every source family must be verified before broader use.
- **Entities:** articles, authors, categories, tags, discussions, media assets, page definitions, menus, icons, design tokens, themes, responsive contracts, site settings, creatives, placements, and typed relationships.
- **Identifiers:** stable type-prefixed IDs; relationships use canonical IDs and expected target types.
- **Serialization:** UTF-8 Markdown, YAML 1.2 safe subset, LF line endings, deterministic key/list ordering where semantic, final newline.
- **Contracts:** versioned entity schemas, content body grammar, consumer contract v1, database release contract v1, content-write-v1 request protocol, and immutable manifests/checksums.
- **Data quality/lineage:** migration evidence and accepted exceptions remain separate from canonical records; generated outputs identify their source SHA.
- **Test vs production data:** synthetic fixtures may be used for tests only. Issue #392 performance evidence must come from genuine qualifying deployments; no synthetic/no-op activity counts.
- **Rights and permitted purposes:** repository-level MIT licensing does not establish rights to all imported articles, author contributions, discussions, or media. Per-record rights metadata and public-release eligibility govern; source-family redistribution rights remain OPEN.
- **Retention/deletion:** Git history and immutable releases preserve provenance. Physical deletion is separately gated; a comprehensive retention and data-subject deletion policy is OPEN.
- **Sensitive data:** author/discussion records may relate to identifiable people. No complete privacy inventory or jurisdictional assessment is documented; treat this as OPEN.

## 10. Architecture and Technical Decisions

### 10.1 Context and component boundaries

The database owns canonical content and typed relationships. Migration tooling owns extraction evidence and reconciliation. Validators and exporters derive deterministic projections. Release workflows publish immutable artifacts and channel pointers. Consumers read exact snapshots and own their renderer/build/deployment. GitHub Issues, PRs, and Actions provide controlled content-change transport.

### 10.2 Architecture diagram / description

    Pinned source snapshot
        -> migration inventory, mappings, and reconciliation evidence
        -> canonical Markdown records + typed relationships
        -> schemas, validators, deterministic export
        -> immutable release artifact + manifest + checksums
        -> preview / production channel pointer
        -> read-only consumer contract
        -> downstream renderer, build, and deployment

    Authorized content Issue
        -> content-write-v1 validation and optimistic concurrency
        -> isolated branch and pull request
        -> exact-head required checks
        -> native auto-merge and merge-SHA read-back
        -> terminal Issue result and closure

### 10.3 Technology choices and rationale

- Git and GitHub provide immutable history, reviewable diffs, branch protection, releases, and Actions automation.
- Markdown with YAML 1.2 frontmatter keeps content inspectable and renderer-neutral.
- Python tooling provides schema validation, migration, deterministic export, and test automation.
- JSON manifests and SHA-256 digests bind artifacts and consumer inputs to exact revisions.
- GitHub Actions is the CI/release execution platform; no always-on external control plane is required for normal content reads.

### 10.4 Alternatives considered and trade-offs

A hosted CMS/headless CMS may offer a richer editorial interface and managed API but introduces service ownership and a different source-of-truth boundary. A relational database/API may offer query and transaction capabilities but requires an operational service. Framework-specific files simplify one renderer but reduce portability. The chosen Git-native model favors provenance, review, deterministic releases, and renderer independence at the cost of a less polished authoring UX and GitHub platform dependence.

### 10.5 Interfaces, APIs, events, and integration contracts

- Canonical record and relationship schemas under schemas/.
- CLI commands for list, show, validate, search, create/update, and exact-SHA export.
- Issue-linked content-write-v1 request protocol.
- Consumer contract v1 and database release contract v1.
- Release manifest, artifact digest, and preview/production channel pointer.
- Gateway is an optional repository-administration/orchestration interface, not a consumer data API.

### 10.6 External dependencies, licensing, costs, quotas, and fallback behavior

GitHub repository, Actions, Releases, and API availability are external dependencies. Source extraction depends on the pinned source repository and its exposed fields. GitHub rate limits and workflow availability can delay operations; retries must remain idempotent and SHA-bound. No hosted service cost, commercial dependency, or paid provider is documented. MIT license applies at repository level; third-party content/media rights remain separately governed.

### 10.7 Architecture Decision Records

The inspected architecture decisions are recorded in database/ENTITY-MODEL.md, database/STORAGE-CONTRACT.md, docs/phdnews/content-management-and-consumer-release-architecture.md, docs/phdnews/consumer-contract-v1.md, and docs/phdnews/database-release-contract-v1.md. A separate ADR index is OPEN if maintainers want numbered decision records.

## 11. Security, Privacy, and Regulatory Applicability

- **Threat model and trust boundaries:** public Git repository, source snapshots, GitHub Actions runners/tokens, issue/PR inputs, immutable release assets, and downstream consumers. A complete formal threat model is OPEN.
- **Authentication/authorization:** content writes are restricted by repository workflow policy and owner/actor checks; changes are PR-based. Gateway operations require a qualified GitHub App installation and exact capability contract.
- **Secrets and audit:** GitHub Actions secrets/tokens are used by workflows; logs, PRs, Issues, and release manifests provide operational evidence. Encryption-at-rest details and centralized audit retention are platform-managed or OPEN.
- **Input safety:** schemas and safe YAML parsing reject unsupported constructs; arbitrary file paths and direct main writes are not part of the content-write contract.
- **Privacy:** author and discussion data may identify people. Data classification, lawful basis, data-subject request handling, and retention policy are OPEN.
- **Rights:** public release eligibility must respect record-level lifecycle and media-rights metadata. Legal review of imported source content is OPEN.
- **Jurisdiction/regulation:** OPEN. No GDPR or other regulatory compliance claim is made by this specification.
- **Specialist review:** legal/content-rights and privacy review are required before asserting unrestricted redistribution or processing compliance.

## 12. Industry-Specific Requirements

The project operates in a digital publishing/news-content context. Relevant controls are editorial provenance, stable author/content identity, moderation state for discussions, media rights, publication lifecycle, correction traceability, and reproducible public snapshots. The repository does not establish journalistic fact-checking policy, editorial governance, or legal review procedures; these remain OPEN and belong to the publication owner. No healthcare, finance, or other unrelated regulatory requirements are inferred.

## 13. UX, Accessibility, and Localization

- **User journeys/interfaces:** maintainers use GitHub Issues, PRs, Markdown, and command-line validation. There is no dedicated CMS/editorial UI documented.
- **Accessibility:** accessibility of the reader-facing site belongs to each downstream consumer. No repository-wide WCAG target or audit is documented.
- **Languages/locales:** locale is represented in record schemas. The authoritative supported locale set and fallback policy are OPEN; do not infer them from a single example record.
- **Error feedback:** validation reports, workflow logs, Issue comments, PR checks, and explicit stale/conflict states provide maintainer feedback.
- **Reader UX:** navigation, responsive behavior, accessibility, and performance must be verified in the consuming renderer, not inferred from database validity.

## 14. Deployment and Operations

- **Installation/prerequisites:** GitHub repository access, Python 3, and the dependency sets in requirements-test.txt / requirements-preview.txt.
- **Configuration/environments:** repository-owned workflow configuration and protected branch/rulesets; preview and production channel pointers are separate.
- **Deployment modes:** local validation, CI validation, immutable release build, preview channel, production channel, and downstream consumer build/deployment.
- **Observability:** GitHub Actions logs, acceptance reports, workflow run IDs, PR checks, issue result comments, release manifests, and digests. Service metrics/traces/alerts for all downstream consumers are OPEN.
- **Backup/restore:** Git history and immutable releases provide versioned recovery inputs. Independent backup frequency, retention, and disaster-recovery objectives are OPEN.
- **Upgrade/rollback:** schema and consumer contracts are versioned. Consumers pin exact releases. Rollback changes a channel pointer to a previously validated immutable release; existing tags/artifacts are not rewritten.
- **Support/maintenance:** repository maintainers own code and data changes. Formal support hours, escalation, and SLA are OPEN.

## 15. Quality Strategy and Test Plan

- **Unit/integration/contract:** Python unittest suite, schema parsers, reference validation, consumer contract, release contract, content-write lifecycle, and security tests.
- **Primary commands:** make test; make database-check; make content-validate; make extraction-content-validate; make consumer-test; make release-test; make release-build; make release-verify; make content-security-check.
- **Determinism:** rebuild from the same exact source SHA and compare generated outputs/digests.
- **Failure/recovery:** stale base, changed PR head, duplicate request, invalid reference, failed required check, MERGE_PENDING, and idempotent retry.
- **Performance:** Issue #392 requires 20 genuine cache-hit warm incremental Pages deployments; the 60-second p95 objective is not yet measured (0/20).
- **Quality gates:** PR gate, canonical database build/validation, preview validation, consumer contract tests, release verification, and exact-head read-back.
- **Evidence retention:** acceptance report, workflow runs, PR/Issue links, immutable release manifests, and source/build SHAs.

## 16. Delivery Plan and Milestones

| Milestone | Outcome / deliverables | Dependencies | Acceptance gate | Status |
|---|---|---|---|---|
| M0 Discovery | Source inventory, product boundary, migration scope, and risks. | Source evidence | Inventory and explicit scope/exceptions. | VERIFIED |
| M1 Architecture & contracts | Entity model, storage contract, consumer/write/release contracts. | M0 | Versioned contracts and schema tests. | VERIFIED |
| M2 Foundation | Parsers, schemas, migration tooling, validators, test foundation. | M1 | Deterministic validation and test suite. | VERIFIED |
| M3 Core product | Canonical records, relationships, search/export, issue-linked writes. | M2 | Acceptance report with zero schema/reference/body-link errors. | VERIFIED with documented exceptions |
| M4 Hardening | Rights/lifecycle gates, concurrency, recovery, performance evidence. | M3 | Security/recovery checks and natural performance samples. | IMPLEMENTED; #392 and source exception remain |
| M5 Release | Immutable artifacts, manifests, channels, pinned read-only consumer. | M4 | Release verification and consumer contract tests. | VERIFIED for repository contracts; downstream production adoption OPEN |

## 17. Execution Backlog

Do not duplicate existing Issues. The current known items are:

- **Issue #427 — accepted author-identity source exception:** closed with an accepted unresolved exception. Objective: obtain a source projection with a verified stable numeric author identity. Until then, retain the exception; never join by name or guess IDs.
- **Issue #392 — warm incremental Pages measurement:** deferred, non-blocking, 0/20 qualifying samples. Objective: collect 20 genuine cache-hit incremental deployments and evaluate the 60-second p95 objective. Synthetic/no-op activity is not acceptable.
- **Issue #455 / PR #456 — preview recovery:** automated checks are green and native auto-merge is enabled, but the repository's independent-approval rule currently blocks merge. Do not bypass the rule.
- **Issue #451 / PR #452 — shared baseline update:** existing Bootstrap update is stale and its branch name does not satisfy the destination validator; preserve its useful changes and replace it through the qualified Template Update path after the Gateway compatibility source is reconciled.
- **Issue #291:** machine-maintained pending-work state. Do not edit the generated payload manually.
- **Issue #458 / PR #459:** this documentation alignment work; it does not change canonical records or migration evidence.

## 18. Release and Distribution

- **Versioning:** database releases are immutable and identify an exact source commit; the database release contract defines the tag/artifact naming.
- **Artifacts:** canonical JSON snapshot, release manifest, and checksum evidence; consumer contract and schema versions are recorded.
- **Provenance:** source SHA, artifact digest, manifest, and workflow evidence bind the release to its input.
- **SBOM/signatures:** a repository-wide SBOM or cryptographic signing policy is OPEN; do not claim one exists without an artifact.
- **Installation/upgrade:** consumers pin an immutable release or exact SHA, verify digest/contract compatibility, and build their own projection.
- **Rollout/rollback:** preview and production channels point to immutable releases. Rollback repoints to a previously validated release; tags and assets are not mutated.
- **Support policy:** OPEN.

## 19. Risks and Mitigations

| Risk | Likelihood / impact | Mitigation | Owner | Trigger / evidence |
|---|---|---|---|---|
| Stable author identity absent from source projection. | Medium / High | Keep explicit exception; obtain verified source field; prohibit name joins. | Source owner OPEN | Issue #427; source exposes name only. |
| Imported content/media redistribution rights incomplete. | Medium / High | Require per-record rights evidence and release eligibility; obtain legal review. | Publication owner OPEN | Rights metadata and source license review. |
| Warm incremental performance baseline absent. | Medium / Medium | Collect natural cache-hit deployments; do not synthesize samples. | Operations owner OPEN | Issue #392 at 0/20. |
| Downstream production availability/SLO not documented. | Medium / Medium | Define consumer ownership, monitoring, and SLO before production claims. | Consumer owner OPEN | No repository-wide SLA evidence. |
| GitHub Actions/API availability and quotas. | Medium / Medium | Idempotent retries, exact-SHA binding, immutable artifacts, documented fallbacks. | Repository maintainers | Workflow/API failures and rate limits. |
| Documentation drift. | Low / Medium | Documentation regression tests and acceptance-report links. | Repository maintainers | Issue #458 / PR #459 and docs checks. |

## 20. Success Metrics and Product Validation

- **Data integrity:** zero schema errors, dangling references, and body-link errors for an accepted snapshot.
- **Reproducibility:** deterministic export/artifact digest for the same source SHA.
- **Write safety:** every content change is issue-linked, expected-SHA-bound, PR-reviewed, and merged only after exact-head checks.
- **Consumer integrity:** consumers verify immutable manifest, source SHA, artifact digest, and supported contract versions.
- **Performance:** 20 natural warm incremental Pages samples and p95 at or below 60 seconds; current baseline is 0/20.
- **Adoption:** number of active consumers, reader usage, and editorial workflow satisfaction are OPEN; no external adoption claim is made.
- **User validation:** interviews/usability studies and editorial workflow acceptance are OPEN.
- **Known limitations:** author identity source exception, unmeasured warm incremental performance, rights/privacy review, and downstream production operations.

## 21. Definition of Done and Status Semantics

- **PLANNED:** defined but not implemented.
- **IMPLEMENTED:** code/configuration exists; this alone does not establish correctness.
- **VERIFIED:** acceptance criteria passed with reproducible evidence at an identified commit/version.
- A release is not production-ready solely because CI passes.
- A canonical dataset is not legally cleared solely because schema validation passes.
- A consumer contract is not proof that every downstream deployment is live or meets an SLA.
- An unresolved source exception remains visible until authoritative evidence resolves it.

## 22. Open Decisions and Assumptions

| ID | Decision / assumption | Why it matters | Owner | Due / trigger | Status |
|---|---|---|---|---|---|
| D-001 | Verified stable author identity source field. | Prevents incorrect person merges and supports reliable attribution. | Source owner OPEN | When source projection exposes a stable numeric ID. | OPEN; accepted exception #427 |
| D-002 | Warm incremental Pages performance baseline. | Determines whether the 60-second p95 objective is met. | Operations owner OPEN | After 20 genuine qualifying samples. | OPEN; Issue #392 0/20 |
| D-003 | Rights and permitted redistribution for each imported source family. | Required before broader public redistribution. | Publication/legal owner OPEN | Before public release of affected content. | OPEN |
| D-004 | Privacy classification, retention, and data-subject workflow. | Author/discussion data may identify people. | Privacy owner OPEN | Before handling non-public or regulated data. | OPEN |
| D-005 | Production consumer ownership, monitoring, and SLO. | Separates database validity from service reliability. | Consumer owner OPEN | Before claiming production service readiness. | OPEN |
| D-006 | Formal product owner, customer roles, and validation method. | Needed for roadmap prioritization and any commercial claims. | Product owner OPEN | Before market/commercial positioning. | OPEN |

## 23. Change History

| Date | Version | Change | Evidence / decision |
|---|---|---|---|
| 2026-12-27 | 1.0 | Initial evidence-grounded execution specification. | Issue #458 / PR #459; repository README, contracts, acceptance report, and work plan. |
