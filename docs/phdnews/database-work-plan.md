# Clean Markdown database implementation work plan

## Current snapshot — 2026-12-27 (main base 09b9879232cd786f2d8bc7d374c44dfc0872a515)

> This is a point-in-time operational snapshot from the exact main SHA above. It supersedes the earlier 2026-12-27 snapshot below without rewriting historical checkpoints. PR #462 is the active documentation/Roadmap change; original PR #459 and recovery PR #461 were closed as superseded after commit-message policy failures. This documentation work does not change canonical records or migration evidence.

### Canonical database and acceptance evidence

- The canonical source remains `database/records/` and `database/relationships/`. The top-level `content/` and `relationships/` trees remain preserved migration/extraction evidence.
- The accepted baseline contains **1,043 typed records**: 717 record-family records and 326 typed relationships, including 80 media assets and 268 taxonomy terms. All 80 canonical media assets use schema v2; local build inputs and historical source paths remain in the noncanonical migration manifest.
- The committed acceptance report at this base SHA records **1,091 tests**, zero canonical schema errors, zero dangling references, and zero body-link errors. Its overall status remains `passed_with_documented_exceptions`.
- On PR #462, the canonical workflow regenerated only `repository_test_suite.test_count` in `migration/reports/database-acceptance.json` from 1,091 to 1,095 to reflect four documentation regression tests. Canonical records, migration manifests, source inventories, and reconciliation outputs remained unchanged.
- W3 database operations and W4 read-only consumer/release contracts are implemented. Content writes are issue-linked and expected-SHA-bound; consumer reads are pinned and read-only.
- Issue #427 is closed with an accepted unresolved author-identity exception. The pinned source projection exposes `author.node.name` but no verified stable numeric identity. Name-based joins and guessed IDs remain prohibited.
- Issue #392 remains deferred and non-blocking at **0/20** qualifying warm incremental Pages samples. The 60-second p95 objective is evaluated only from genuine cache-hit incremental deployments; cold builds, synthetic commits, and no-op deployments do not count.
- PR #460 merged the preview-recovery correction at this base SHA. Empty optional report output no longer causes a secondary JSON decode failure; malformed non-empty evidence and stale-base PR reconstruction remain fail-closed.

### Exact live GitHub state

- Default branch `main`: `09b9879232cd786f2d8bc7d374c44dfc0872a515`.
- Open non-PR Issues: #458 (documentation/Roadmap work), #392 (deferred warm incremental measurement), and #291 (machine-maintained pending-work state). PR #462 is the active pull request linked to Issue #458.
- Issue #451 and Issue #455 are closed. PR #452 and PR #456 are closed without merge; PR #460 is merged; PR #459 and PR #461 are closed as superseded.
- PR #462 targets main from docs/issue-458-align-project-docs-and-roadmap-recovery-2 and is based directly on main SHA 09b9879232cd786f2d8bc7d374c44dfc0872a515; its mutable PR head is verified from GitHub during each validation. PR #459 and PR #461 were closed as superseded because their respective branches contained commit subjects rejected by the repository commit policy; neither history was rewritten. The recovery-2 branch contains the seven intended documentation/test files and retains the current main acceptance report pending canonical regeneration.
- The stale-base preview reconstruction was repaired by updating the original branch with the current main ancestry; preview validation and the follow-on Pages workflow both succeeded on the current main base. PR #461 must still pass the full canonical database workflow and repository policy checks on its final head.

### Branch inventory and lifecycle

- `main` — default branch at `09b9879232cd786f2d8bc7d374c44dfc0872a515`; retain.
- `database-channels` — protected release-channel pointer at `59bc8507947f6ab3e74567b65cb6201cd8050ec7`; retain as operational state.
- `chore/issue-451-bootstrap-gateway-refresh` — unprotected, no unique commits relative to main, no open PR; terminal candidate for guarded deletion after linked-work and workflow checks.
- `chore/issue-451` — unprotected branch at `fd6db5b36cda46c8561bb90297b8312eb59c4ddc`; contains 28 useful Bootstrap-managed changes from the v1.1.3 source used by closed PR #452. Preserve until the v1.1.4 replacement path is available and the changed-file set is reconciled.
- `fix/issue-455-tolerate-empty-recovery-output` — unprotected branch at `62d963a20948fb5f3623082793aa594a34aed5f4`; superseded by merged PR #460. All four branch-specific changed paths have exact type/mode/blob-SHA equality with main; terminal deletion candidate pending Gateway authorization.
- docs/issue-457-align-project-docs-and-roadmap — branch from closed PR #457; its commit history is an ancestor of the replacement documentation work. Preserve until PR #462 is merged and path/blob equivalence is verified.
- docs/issue-458-align-project-docs-and-roadmap — original PR #459 branch, now closed as superseded after commit-policy failure; its content is preserved in the recovery PR. Retain until PR #462 merges, then verify exact path/blob equivalence before guarded deletion.
- docs/issue-458-align-project-docs-and-roadmap-recovery-1 — closed PR #461 branch; its follow-up commits failed the commit-message policy, but all seven intended files are preserved in recovery-2. Retain until PR #462 merges, then verify exact path/blob equivalence before guarded deletion.
- docs/issue-458-align-project-docs-and-roadmap-recovery-2 — active PR #462 branch based directly on current main; retain through merge, then complete branch lifecycle and read-back.
- The generated Issue #291 state must be refreshed by its workflow after terminal branch dispositions; do not edit its JSON body directly.

### Shared baseline dependency

Bootstrap v1.1.4 is published as an immutable release. The configured Gateway consumer pin remains v0.3.3, and its executable GH-021 Template Update source contract still names the v1.1.3 commit `944e2a687ca46dd47eab3f801056e1f9c04024bc`. The v1.1.4 source commit is `b4832535dfa02725f0585025fc3cc428d3c0d104`; it is not accepted by the currently pinned GH-021 source contract. Do not send an unqualified Preview or copy files manually. Reconcile/upgrade the Gateway contract first, then create a fresh issue-linked v1.1.4 update PR while preserving the useful v1.1.3 branch changes.

### Operational conclusion

The canonical database and consumer contracts are implemented and pass their committed acceptance gates with the documented source exception. The remaining product evidence gate is Issue #392; Issue #427 remains an accepted source limitation. PR #462 is the active independent documentation task. The protected `database-channels` branch is intentionally retained. Branch cleanup is pending Gateway write-permission qualification; the configured App installation currently exposes only `metadata:read` and `contents:read`, insufficient for GH-005 guarded deletion or GH-020 PR-branch update. This snapshot does not claim that source rights, privacy, author identity, performance, or downstream production-service questions are resolved.

**Goal:** Replace the current extraction-shaped record tree with a curated, renderer-independent Markdown database. Gatsby is not a target runtime or compatibility requirement.

## Previous snapshot — 2026-12-26 (after PR #448)

- Default branch `main` is at `b2914786f11e13cd03058457fd9a8df9a856cba4`; PR #448 merged and closed Issue #445.
- The canonical database contains 1,043 typed records: 717 record-family records and 326 typed relationships, including 80 media assets and 268 taxonomy terms. All 80 canonical media assets use schema v2; migration-only source-path evidence remains outside canonical records.
- The clean-database promotion and read-back report passed: 395 records were promoted/reconciled; 1,043 canonical records validated; schema errors, dangling references, and body-link errors are all zero.
- The complete repository test suite passed **1,086 tests**. Pinned consumer, preview validation, and repository policy checks passed.
- The pinned read-only consumer contract v1 accepts media schema versions 1 and 2. The v2 consumer path uses canonical metadata and public `source_url` values only; it does not read the migration manifest or write back to the source database.
- **W3 — database operations is complete.** The CLI supports list/show/validate/search/export and schema-driven create/update across registered entity families. Optimistic concurrency uses an expected base SHA and optional expected record digest. The issue-linked `content-write-v1` workflow validates requests, creates an isolated branch and PR, checks the exact head, and enables auto-merge only after required checks. See `content-write-operations.md` and `content-request-auto-merge-lifecycle.md`; Issues #266 and #325–#327 are closed, and PRs #329/#353 are merged.
- **W4 — consumer contract is complete.** Immutable release snapshots, manifests, preview/production channels, and the pinned consumer contract are implemented; `database-channels` remains the protected release-channel pointer.
- The one accepted migration exception remains `migration_exception:author-identities-unresolved` (closed Issue #427). The pinned private source exposes only `author.node.name`; a verified source projection containing `User.databaseId` is still required. Name-based joins and guessed IDs remain prohibited.
- Issue #392 is a deferred, non-blocking operational measurement: **0/20** qualifying warm incremental Pages samples. The latest main Pages deployment (run [52002909027](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/52002909027), source `b2914786f11e13cd03058457fd9a8df9a856cba4`) used renderer 0.3.0 but was a cold build (`cache_hit=false`, 1,069 pages rendered, zero reused); it is not counted.
- The only branches remaining are `main` and the intentionally protected `database-channels`. Superseded feature branches for PRs #442, #446, and #447 were deleted through Gateway after preservation/disposition review; the PR #448 branch was automatically deleted on merge.
- Machine-managed Issue #291 now reports no active issues, open PRs, or unlinked branches; do not edit that generated state directly.
- No other agent-executable implementation backlog is known. The remaining follow-ups are the accepted source-identity exception and the naturally accumulated Pages measurement; neither blocks normal development or releases.

## Historical baseline at PR #237

At the PR #237 head, the canonical database is YAML-first under `database/records/` with typed relationships under `database/relationships/`. It contains 704 record-family records and 324 relationship records (1,028 typed records total): 382 core records, 45 discussions, four menus, 154 icons, one icon map, two page definitions, 61 design tokens, one theme, two responsive contracts, 14 advertising creatives, and 38 advertising placements. The relationships comprise 203 navigation, 83 design-system, and 38 advertising edges. The ten previous home/topics navigation exceptions have been retired after exact typed page-definition targets were added. Top-level `content/` and `relationships/` remain migration/extraction staging outputs; they are not the canonical source of truth.

The content CLI now reads and validates the clean database and supports `list`, `show`, `validate`, `create-article`, `create-tag`, `update-article`, and `reply`. Search, export, broader entity operations, and a complete PR-based write workflow remain unfinished. Gatsby is not a target runtime; future renderers are consumers of an exact canonical commit only.

The repository has versioned schemas for core content, discussions, media, navigation, icons, design tokens, themes, and other presentation entities. Schema existence alone does not prove that all source fields have been reconciled or all runtime contracts have been promoted.



## Canonical advertising promotion and runtime contract — 2026-12-19

- PR #224 promoted 14 creative records, 38 placement records, and 38 typed placement-to-creative relationships into the canonical database. The five disabled/commented placements remain inactive; Ad13 remains explicitly unconfirmed. The promotion is pinned to source commit `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4` and Build commit `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- PR #225 added a renderer-independent placement resolver. It preserves source visibility for topics archive page 1/later pages and `noTopicsAd`, same-route navigation behavior for Ad1–Ad3, current-route exclusions for Ad9–Ad11, and Ad14 route overrides. Ordering is deterministic by source call-site line within each page/component context.
- The 14 pinned ad component files contain no per-ad analytics APIs. Ad1–Ad3 click handlers perform same-route `SharpNavigate` navigation only. The tracking contract records no per-ad impression/click/conversion metrics and forbids synthetic totals; it does not assert that site-wide analytics elsewhere are absent.
- Issue #144 is complete and closed. The full repository test suite passes 653 tests; the consolidated acceptance report is `passed_with_documented_exceptions` with 712 record-family records and 314 typed relationships.

## Workstreams and gates

### W0 — Boundary and inventory

- Freeze the meaning of current `content/` and `relationships/` as migration/extraction outputs.
- Establish `database/` as the clean canonical target.
- Inventory record families, counts, formats, body types, raw legacy payloads, duplicate identities, unresolved references, and source provenance.
- Identify records that are editorial content versus presentation configuration versus migration evidence.
- **Exit:** reproducible inventory with exact revision, counts, representative samples, and no silent reclassification.

### W1 — Canonical model and format

- Reconcile the current schemas with the clean entity model.
- Freeze YAML 1.2 frontmatter and a renderer-neutral body grammar.
- Define stable canonical ID strategy and deterministic file naming.
- Define taxonomy normalization, author identity, media, discussion trees, and typed relationship rules.
- **Exit:** parser/serializer conformance fixtures, round-trip determinism, schema validation, and migration mapping rules.

### W2 — Curated migration

- Import each entity family into `database/records/` through a versioned, idempotent importer.
- Normalize article bodies from legacy HTML to semantic Markdown and typed blocks.
- Deduplicate entities using source identity and reviewed equivalence rules, never display labels alone.
- Reconcile taxonomy memberships, author attribution, discussion parentage, media references, page/presentation contracts, and source exceptions.
- Preserve raw source evidence separately; never place bulky GraphQL/page-data wrappers into canonical records.
- **Exit:** every source record has an explicit disposition; all canonical references resolve; critical exceptions are closed or explicitly accepted with owner rationale.

### W3 — Database operations

- Keep all content reads and validation on `database/records/` and `database/relationships/`; generated indexes/exports are deterministic projections of the clean records.
- The CLI supports list/show/validate/search/export and schema-driven create/update for registered entity families. Writes pin the expected base SHA and can pin an expected record digest.
- The issue-linked `content-write-v1` workflow validates payloads and references, enforces idempotency and stale-base rejection, creates an isolated branch/PR, validates the exact final head, and enables auto-merge only after required checks. Direct agent writes to `main` remain prohibited.
- **Exit: Complete.** Integration tests cover fixtures and the representative migrated dataset, stale-base rejection, optimistic concurrency, and PR-based mutation evidence. See `content-write-operations.md` and `content-request-auto-merge-lifecycle.md`.

### W4 — Consumer contract

- Publish immutable, pinned database snapshots with exact Git SHAs, schema versions, manifests, and preview/production channel pointers.
- Define and test a consumer adapter independent of a particular framework; the pinned read-only consumer contract v1 validates the same database revision without writing back into canonical records.
- Keep Fastfeed/Astra integrations as separate consumer adapters; they must not alter canonical records or introduce runtime dependence on Gatsby.
- **Exit: Complete.** Consumer conformance, immutable release verification, and channel resolution are implemented; `database-channels` is intentionally protected.

## Acceptance criteria

The project is not complete because extraction counts are high or all existing files pass their current validator. Completion requires:
1. a clean YAML-first canonical database with renderer-neutral Markdown bodies;
2. a complete source-to-canonical disposition ledger;
3. no duplicate canonical identities;
4. zero dangling internal references;
5. documented and tested body grammar and parser round trips;
6. traceable provenance and explicit unresolved exceptions;
7. deterministic projections from an exact commit SHA;
8. operational content read/write tools targeting the clean database only;
9. consumer independence demonstrated without Gatsby.


## Progress — 2026-12-18

- Clean database boundary accepted under ADR-008.
- Five taxonomy canary records, 214 additional description-free tags, and four description-free categories are present (219 tags and four categories; 223 clean taxonomy records total).
- The source taxonomy index contains 268 unique names and 268 unique slugs: 13 categories and 255 tags. No duplicate name/slug groups, metadata conflicts, or verified WordPress database identifiers were found.
- Thirty-six description-bearing tags and nine description-bearing categories remain held. One description-bearing tag is present in the canary with its HTML description intentionally omitted.
- Article, author, discussion, media, presentation, and relationship families still require independent canonicalization.


## HTML description conversion progress — 2026-12-18

- Audited all 46 non-empty taxonomy descriptions (37 tags, nine categories) and 310 link occurrences.
- The 268 taxonomy routes and 33 article routes resolve all 221 of 221 typed internal link occurrences when article links use the stable `permalink_key`. Eight links contain stale slug segments for existing article keys `2ef6` and `56a4`; they resolve to those canonical article IDs.
- Added a deterministic standard-library HTML-to-Markdown staging converter with typed `phdnews://` links, external link preservation, unsafe-scheme removal, table/list/figure handling, output hashes, and an exception ledger.
- Added media-rendition lookup: the 277-row media URL index maps 38 image asset UUIDs; the taxonomy-description image resolves to its `media_asset` identity. The three missing source variants and any unindexed video remain explicit media exceptions until the clean media records are imported.
- Added converter unit fixtures. The taxonomy converter has now run against the pinned source snapshot in GitHub Actions, and its deterministic check passed.
- Staged output must not be promoted until the 33 article targets exist in the clean database, media references are reconciled, and all exceptions are reviewed.


## Article HTML audit and staging progress — 2026-12-18

- Audited all 33 extracted article bodies: 277,919 HTML characters, 480 links, 32 tables, 38 figures, five images, and one video.
- All 220 typed internal links (113 article, 47 tag, 60 category) resolve through stable article permalink keys and the complete taxonomy route index. Sixty root-relative links and 196 external links remain ordinary links; four fragment-only links remain fragments.
- Article tag IDs are mapped through the extracted tag records' stable IDs and `uri_locator` values; category IDs map through the 13 extracted category records. This avoids inferring identity from array order.
- Article author IDs are source aliases, not the canonical author record IDs. The converter maps each alias through the author's `schema_org_person_uri` source identifier to one of the three canonical author records.
- One of five article body images resolves through the current media index; four images and one video remain explicit media crosswalk exceptions. The article converter stages clean Markdown article and author records without writing to `database/records/`.
- The article/author staging command, deterministic check, and schema/reference validator passed in GitHub Actions: 33 articles, three authors, 78 media targets, and 268 taxonomy targets; 114 staged/source-reference records were schema-validated with zero schema, reference, or typed-body-link errors. The extraction-shaped promotion, deterministic rebuild, repository test suite, and consolidated acceptance report also passed. Media/semantic exceptions remain documented; the staged articles were subsequently promoted as draft records only after the clean-database importer validated their references.

## Canonical CLI schema registry prerequisite — 2026-12-18

PR #206 adds the versioned author and media-asset schemas to the clean database CLI registry. The CLI test fixtures now load both schemas, and regression tests verify schema validation plus author/media reference validation through the full clean-dataset validator. This enables canonical dataset validation to recognize these record families; it does not itself promote staged records into `database/records/`.

The schema-registry prerequisite was merged in PR #206 and tracked by issue #205. The complete core-record importer and promotion are tracked under issue #207.


## Core canonical record promotion — PR #208

- Added `scripts/promote_clean_database_records.py` with dry-run, atomic write, and deterministic check modes. It reconciles source taxonomy IDs, staged taxonomy descriptions, articles, authors, and media assets against the existing canonical dataset before writing.
- Promoted 382 records into `database/records/`: 33 articles, three authors, 78 media assets, 255 tags, and 13 categories.
- Promoted 46 Markdown taxonomy descriptions: 45 newly created taxonomy records and one body update to the existing canary. Existing curated taxonomy metadata was preserved.
- The pinned input digest is `69f1776a5d8567900ba3c29bc3f71c3e45a0066f34f3e5c67e2ef2918e5cfb87`; source revision `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`, Build revision `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- Clean-database validation reported 382 validated records, zero schema errors, zero reference errors, and zero typed body-link errors. The deterministic check passed after promotion.
- The shared reference validator also checks author profile-media IDs and nested Open Graph/Twitter image IDs, so these media references are included in both staging and clean-database validation.
- Articles remain draft records with migration review state; no publication is inferred. Media exceptions remain documented. This increment does not complete discussion, presentation, navigation, advertising, design, or site-settings migration, nor does it complete the editorial read/write/export toolchain.


## Discussion promotion — PR #211

- Promoted all 45 source-backed discussion entries into `database/records/discussions/`: 31 root topics and 14 replies.
- Parent and thread-root references use pinned Build permalink keys. Unexposed author identities, unknown moderation state, unavailable container body, and malformed source date projections remain explicit; none are inferred.
- The importer is deterministic and refuses to overwrite a differing canonical record. The full database workflow validates the discussion graph and references.

## Navigation and icon promotion — PR #214

- Promoted four menus with 47 items and represented all 24 active `NavItem` call sites. Forty active and seven commented-out items retain their source visibility state.
- Promoted 154 glyph records and a complete 154-entry icon map; all 68 used icon classes resolve.
- Added 193 typed relationships. Twenty-four internal destinations resolve to canonical category, tag, or article records by exact source URI/permalink identity; ten home/topics page-definition targets remain explicit exceptions.
- All 34 internal destination paths were checked against the pinned 421-file Build route manifest. No route-path or icon exceptions remain.
- The renderer-neutral projection helper preserves nested menus and source active-path matching without introducing Gatsby as a runtime dependency.

## Design-system promotion — PR #216 (merged)

- Promoted 61 design tokens, one theme with mode `unknown`, two responsive contracts, and 83 typed design-system relationships.
- The source audit covers 31 SCSS files (nine application, 22 vendor), the additional style module, and 13 Gatsby templates. It identifies 17 active width breakpoints, 25 active media rules, five commented-out rules, and three widths found only in commented rules.
- Two staging records that mislabeled the 1300px page-container and 600px timeline-container Sass values as breakpoints are deduplicated into the existing sizing tokens.
- Vendor files, the vendor reduced-motion query, commented rules, and component-specific literal declarations are explicitly excluded with evidence. No global spacing, radius, or shadow tokens and no dark/high-contrast theme variants are inferred.
- PR branch acceptance inventory: 660 record-family records, 276 typed relationships, 936 total; zero schema errors and zero dangling references. The consolidated report distinguishes canonical records from legacy staging and the separate source graph projection.
- Canonical workflow run #50436427280 passed all promotion, deterministic-check, validation, and test steps (642 tests). The acceptance report status is `passed_with_documented_exceptions`; ten migration exceptions and documented media fallbacks remain explicit.
- PR #216 merged as `a994b2f968e2c1b77b054b3d529ac640e774a77e`. The consolidated acceptance report now records 936 canonical records, 660 record-family records, 276 typed relationships, zero schema errors, and zero dangling references.

## Current verified baseline after PR #260/#263 merge and branch cleanup — 2026-12-20 (pre-documentation PR)

This final status reconciliation completes the remaining documentation item in [Issue #258](https://github.com/mojtaba-arvin/phdnews-md/issues/258).

- Default branch: `main`, exact head `0eb73d2ff097679363d7823a19ead07ece4acc74` (verified after PR #260 and PR #263 merged and the superseded provenance ref was deleted; this is the baseline immediately before this documentation-only PR).
- The merged `migration/reports/database-acceptance.json` reports 717 record-family records and 326 typed relationships (1,043 total), 80 media assets, eight Vazir font binary variants, two font faces, zero unresolved external fonts, zero schema errors, zero dangling references, 748 passing tests, and zero migration exceptions. Overall status is `passed_with_documented_exceptions`: five accepted exceptions, two open exceptions, and eight resolved exceptions remain explicitly accounted for. This supersedes the earlier PR #237-era inventory figures above; those historical figures are retained as dated checkpoints.
- Canonical article, author, media, taxonomy, discussion, navigation, design, advertising, and selected site-setting records are present. The latest merged media-rendering increment is PR #256; its canonical database workflow and repository-policy runs both passed on the merged head.
- Gatsby remains migration evidence only; the canonical Markdown database remains renderer-independent. Do not treat extraction-shaped `content/` or `relationships/` data as curated canonical records.

## Current remaining gates — 2026-12-20

- **Taxonomy reconciliation:** Issue #137 is complete: all 691 edges resolve deterministically against 268 taxonomy drafts, with zero ambiguous, duplicate, unavailable, unresolved, or wrong-type edges; forward/reverse indexes and regression tests are present. PR #153 and `migration/reports/taxonomy-membership-reconciliation.json` provide the implementation and evidence. Issue #136 remains open for the full materializer invocation against the pinned source checkout. The upstream source project is private (verified through authenticated source-host access), so an unauthenticated public GitHub-hosted runner cannot clone it; no credential is stored in this public repository. The 298 raw payloads are already materialized with 298/298 source/destination blob-SHA matches and zero missing payloads/digest mismatches (PR #157). Remaining step: run the materializer and its check target from an authorized local checkout or an approved private runner, then attach the exact command output and manifest/check result to #136. No WordPress database IDs or foreign keys are inferred.
- **External assets:** Issue #146 is closed by merged PR #263. Eight Vazir font binaries are vendored and digest-verified, two canonical media-asset records cover regular/bold faces, two typed `uses_font_face` relationships connect them to the font-family token, local CSS and manifest are checked, and all eight external-font exceptions are resolved with OFL 1.1 evidence. Current evidence is [the updated provenance report](../../migration/reports/vazir-font-source-provenance-v2.md); the original discovery snapshot remains byte-for-byte unchanged at [the original report](../../migration/reports/vazir-font-source-provenance.md).
- **Runtime contracts:** PR #260 is merged. Issue #147 was closed by the maintainer after the repository-owned contract increment landed. Main now contains the comment request/response-envelope and native subscription-form schemas, a local submission state controller, and deterministic tests for validation, provider/application failure, timeout, manual retry, and duplicate clicks. This closure does not claim live worker persistence/idempotency or Follow.it provider confirmation/error verification; those behaviors remain unverified. Issue #148 remains open for local/self-hosted PWA and browser integration, service-worker/offline/update behavior, download/copy/share, and failure-state handling without external credentials.
- **Database operations:** Search/export, broader entity create/update operations, optimistic concurrency, and complete PR-based writes remain unfinished. Keep all canonical writes scoped to `database/records/` and `database/relationships/`.
- **Consumer conformance:** A pinned-SHA consumer adapter and conformance proof remain outstanding. Any Fastfeed/Astra adapter is separate from the canonical database and must not introduce Gatsby runtime dependence.
- **Branch lifecycle:** Issue #204 is closed as completed. After PR #260 and PR #263 merged and the superseded provenance ref was deleted, the live inventory is exactly one remote branch (`main`, SHA `0eb73d2ff097679363d7823a19ead07ece4acc74`), zero open PRs, and no active workflows on the deleted ref. Repository setting `delete_branch_on_merge=true` is verified; both PR branches were removed automatically on merge. The old ref `docs/issue-146-vazir-font-provenance` at SHA `61708fff7c7f3ea771f1fa6e75467d71aa19f572` was deleted through [Gateway GH-005 request #10268](https://github.com/mojtaba-arvin/github-agent-gateway/issues/10268). Preflight found 59 commits behind, three ahead, and exactly two branch-specific paths; both blobs remain byte-for-byte on `main`: `migration/licenses/vazir-font-OFL-1.1.txt` (blob `e8bd0a93a178e3c40040072d2343be7d2f3f4d31`) and `migration/reports/vazir-font-source-provenance.md` (blob `110f6f70926bb097e09a4d73ba1c23fc9a24ebac`). The result confirmed `preserved_on_default_branch=true`, `changed_path_count=2`, `unique_content_discarded=false`, `archive_tag_used=false`, `expected_sha_guard=true`, and complete branch, issue, and workflow inventories. GitHub ref deletion is non-atomic; the configured owner-standing policy attested the preflight race limitation and final readback confirmed deletion.


## Home and topics page-definition promotion — PR #237

- Validation evidence: canonical database workflow run `50468392063` completed successfully on the promotion inputs (40/40 job steps, including the complete repository test suite); repository policy passed on the same input SHA `2a5082e0fa2243a2f86bfa4f7191c8cd5884f08c`. The workflow then committed its deterministic generated records and reports as `34bc029282e21d3c13843eb33bb821947c0339a6`. A fresh author-triggered validation is required for that generated-output commit because GitHub does not automatically run pull-request workflows for commits pushed with the default Actions token. The validated rerun on `bb52a432b8fb3af128897f04d470e1a55d8ab98f` passed all 40 canonical workflow steps and all six repository-policy checks. The workflow's subsequent idempotent report refresh removed the ten retired navigation exceptions and updated the relationship count from 314 to 324; this generated-report-only commit is `e70900421e9a5e22c44ad69674636956a9c23a7e`.


- Added canonical `page:home` and `page:topics` records using only the pinned Build route paths, source/build revisions, and exact page-data blob identities.
- The navigation promoter now resolves all 34 internal menu destinations into typed relationships, including ten references to the two page definitions.
- The deterministic writer retires only the ten superseded navigation-target migration exceptions created by its own prior run; unrelated exceptions remain untouched. Check mode verifies those exact stale files are absent.
- No page content, locale, status, layout, template, SEO fields, or component instances are inferred. Gatsby remains immutable evidence only.
- Verified canonical inventory after the Vazir asset promotion: 717 record-family records, 326 typed relationships, 1,043 total; zero schema errors and zero dangling references.

## Live operational snapshot — 2026-12-21 (reconciled)

This section supersedes earlier operational branch-count and remaining-gate statements for current execution. Historical checkpoints above remain unchanged.

### Verified mainline and template state

- Default branch: `main` at `da773e7e1669c036fb12cc32ef9b029d076cc766`.
- Merged PRs: #285 (manifest/skill contract fixtures), #287 and #289 (commit-message policy), and #281 (Bootstrap Template Update).
- PR #281 merged at the current main SHA using immutable Bootstrap source `8d648c91cca290e0b238747093491fce6d87f764`, whose `VERSION` is `0.2.1`. The target manifest now declares Bootstrap `0.2.1` (component commit `5567e0df7fd25bbde01494a4c712a86ac40d2437`) and stable Gateway `0.1.2` (commit `3ea399043c2cddc7610c15ce75771ba18af09a49`). This is not the v0.2.2 owner-authorization adoption.
- PR #281 passed the repository-policy and canonical Markdown database workflows before merge. Its merged package-integrity closure declares the linked Bootstrap skills and references, including branch-lifecycle, issue-creation-decision, CI optimization, fast code review, and versioning/release engineering.
- PR #281's branch was automatically removed after merge. No direct push to `main` or force-push was used.
- Stable Bootstrap [v0.2.2](https://github.com/mojtaba-arvin/github-repository-bootstrap/releases/tag/v0.2.2) is published; its functional source is `e395d8b0fc1d78371b4bf6d27788b05575667fe0`. The later release-metadata commit is `63028f275e9b9e5d68d56f6730fc3ca131724d8d`; do not use that metadata commit as the Template Update source.

### Database and consumer work

- **PR #275 — search and pinned export:** open, head `c5b4da1bb03683274f802170b88c8ea80fcfcdf0`; 8 commits ahead / 7 behind current `main`, with GitHub reporting `mergeable=false`. Current-head Repository policy and Canonical Markdown database runs are `action_required`; no passing CI evidence exists for this head. Gateway GH-020 update-branch request [#10833](https://github.com/mojtaba-arvin/github-agent-gateway/issues/10833) has been submitted using the exact expected head SHA; it has not returned a terminal result yet. After read-back, rerun checks and resolve any real conflicts before merge.
- **PR #276 — pinned read-only consumer:** open, head `c2b339cfa3b8c439610387a6a28c80ce235bcf1e`; 22 commits ahead / 7 behind current `main`, with GitHub reporting `mergeable=false`. Its current-head Repository policy and Canonical Markdown database runs are also `action_required`. It depends on #275; update it only after #275 is merged, then require fresh passing checks and full consumer conformance.
- **Issue #136 — raw taxonomy payload materialization:** 298/298 payloads are present and exact source/destination Git blob-SHA matches, with zero missing payloads or digest mismatches. The remaining acceptance item is running the source-root materializer against the pinned private source checkout and recording exact verification output. This requires an authorized private checkout or separately approved private runner.
- **Issue #148 — local runtime/PWA:** PWA foundation is implemented in [PR #296](https://github.com/mojtaba-arvin/phdnews-md/pull/296): native service worker, source-aligned manifest, offline-shell resource gate, update registration, localized offline page, deployment docs, and contract tests. PR #295 was closed as superseded; PR #296 preserves its exact tree in a policy-compliant commit. PR #296 is partial and does not close #148. The eight icon paths have pinned blob identities but their bytes are not materialized; browser-level offline/update/quota tests and the remaining download/copy/share, comments/subscriptions, navigation, and form behaviors remain open. Keep the canonical Markdown database renderer-independent; Gatsby/Workbox must not become required database runtime dependencies.

### Live branch-lifecycle inventory

There are ten non-default remote branches:

| Branch | Head SHA | Current disposition |
|---|---|---|
| `docs/issue-290-roadmap-reconciliation` | `b392174115d7e0fb563df3f1627ec027744cbbec` | Older roadmap snapshot; useful PR #281 workflow/skill evidence is ported to #294. Retire only after #294 merges and path-level comparison confirms no unique useful content remains. |
| `docs/issue-290-roadmap-reconciliation-clean` | Live head: [PR #294](https://github.com/mojtaba-arvin/phdnews-md/pull/294) (this document changes its own branch head). | Active roadmap PR #294. |
| `feat/issue-266-deterministic-search` | `f0155d2e5ad35a3168c1f22ca6eaffcfec8ce128` | Exact tree duplicate of PR #275; preserve until #275 is refreshed and the replacement remains reviewable, then retire through GH-005. |
| `feat/issue-148-pwa-runtime` | `e211cd594639abb0de9198efad0f5cb3040a57e6` | Superseded PR #295 is closed; identical tree transferred to PR #296. GH-005 request #10917 is pending; do not claim deletion before read-back. |
| `feat/issue-148-pwa-runtime-clean` | `1d6da54ff20aeafdd73b6d3f9e33b8b7090534d6` | Active partial PWA implementation PR #296; commit-message check passed, remaining exact-head checks are queued/in progress. |
| `feat/issue-266-pinned-export` | `d29e12c9be2a48c20fdcb16289b50dd63179cb0a` | Exact tree duplicate of PR #275; same guarded retirement condition. |
| `feat/issue-266-search-export` | `c5b4da1bb03683274f802170b88c8ea80fcfcdf0` | Active PR #275; update through GH-020 request #10833. |
| `feat/issue-267-pinned-consumer` | `c2b339cfa3b8c439610387a6a28c80ce235bcf1e` | Active PR #276; preserve until #275 merges and this dependent work is updated. |
| `security/authorize-owner-task-v1-6056661` | `e7b6a54284c34766224cfe65e7f6a5e96979cdf4` | Preserve under #272; no deletion or discard authorized. |
| `security/task-v1-owner-allowlist` | `324ee0701cfdcbbace52c41366fc93d7e37ae3ab` | Preserve under #272; no deletion or discard authorized. |

Tree evidence: both feature duplicates and PR #275 currently resolve to tree `0b477d8e1b3e0fa73389052c5f37dde2cfc5cf1c`; both Task-v1 security branches resolve to tree `ac66116f5b1a5c2dc5ebddb33b7cd71ad3d2747e`. The older roadmap branch resolves to tree `93ab8c45bde3fb3b1d97aa0d2614cb4ec32e2b7e`; the active PR #294 branch is not tree-identical and continues to receive this file's commits, so use the live PR head for its current tree. The useful PR #281 workflow/skill evidence from the older snapshot is now included above; the remaining old-branch-only status is superseded. Retire the older branch only after #294 merges and a final path-level comparison confirms no useful content is lost.

Issue #272 explicitly states that both Task-v1 security refs remain preserved pending the runtime-only owner-authorization repair and that its comment does not authorize discarding their unique commits. Accordingly, Gateway requests #10737 (DISCARD) and #10339 (DELETE) were withdrawn and closed without ref mutation; do not retry them. The rejected persistent owner-ID proposal remains in the closed PR #271 record for audit.

The feature duplicate requests #10752 and #10800 have not produced terminal deletion results and were built against stale default-branch snapshots. Do not infer deletion from preview admission or queue markers. Refresh their exact expected base and replacement-PR head only after #275's GH-020 update has a terminal read-back. The old roadmap branch is likewise retained until PR #294 merges. Issue #291 is a machine-generated pending-work index, not a completion signal; its latest generated snapshot is stale relative to the live branch heads, so let the repository rebuild workflow refresh it after branch/PR changes rather than editing it manually. No GH-005 deletion is recorded as successful; no post-delete 404 read-back has been observed.

### External Gateway dependency and permissions

- Target Gateway qualification [#10770](https://github.com/mojtaba-arvin/github-agent-gateway/issues/10770) is terminal `GATEWAY_INSTANCE_QUALIFIED` / `ok` for repository ID `1493661212`, App `6081322`, installation `189590100`. The verified target permissions are `contents:write`, `pull_requests:write`, `issues:read`, `administration:read`, `actions:read`, and `metadata:read`. This is sufficient for GH-020 branch updates and read-only GH-021 Preview.
- GH-020 request [#10833](https://github.com/mojtaba-arvin/github-agent-gateway/issues/10833) targets PR #275 with expected head `c5b4da1bb03683274f802170b88c8ea80fcfcdf0`; it is pending queue execution and exact read-back.
- Gateway queue issue #10538 remains open. Queue-recovery PR #10825 is merged on protected main; PR #10674 closed without merge and is not the active fix. The GH-020 preview run #50720732317 for request #10833 is still queued; require its own terminal result and exact read-back. Feature GH-005 requests #10752/#10800 remain pending/stale.
- Gateway GH-021 source approval is tracked by [#10795](https://github.com/mojtaba-arvin/github-agent-gateway/issues/10795) and current-main [PR #10885](https://github.com/mojtaba-arvin/github-agent-gateway/pull/10885), exact head `8622d89c566ccdb91f4fb4e58a3f7774a2f35212`, based on Gateway main `eb3260796f45e1b3c95a445c23740ffee5d74b36`; auto-merge is enabled and exact-head checks are queued. Earlier PRs #10827 and #10828 were closed unmerged. It promotes Bootstrap functional source `e395d8b0fc1d78371b4bf6d27788b05575667fe0`; the previously approved `e6bae7a2be0bb20ce78536e1da6869564685a3db` reports `VERSION=0.2.1` and remains compatibility-only. Exact-head CI is pending; no merge or test pass is claimed.
- New-PR GH-021 Apply requires `contents:write`, `workflows:write`, `issues:write`, and `pull_requests:write`. The current target qualification lacks `workflows:write` and `issues:write`; the owner-reviewed permission update is tracked by [Gateway #10830](https://github.com/mojtaba-arvin/github-agent-gateway/issues/10830). No Apply is authorized until those grants are installed and a fresh GH-022 read-back confirms them.
- Target issue [#293](https://github.com/mojtaba-arvin/phdnews-md/issues/293) tracks the new Bootstrap v0.2.2 Template Update. Issue #272 remains the owner-authorization acceptance tracker and closes only after #293 is applied, merged, and read back successfully.

### Remaining execution order

1. Complete GH-020 request #10833 for PR #275; verify the returned head and `behind_by=0` against live `main`, then rerun the exact-head policy/database checks and resolve any genuine conflict.
2. Merge #275 only after passing checks. Then update PR #276 through GH-020, rerun its checks and consumer conformance, and merge it.
3. Merge Gateway PR #10828 to authorize the exact Bootstrap v0.2.2 functional source. Run the read-only GH-021 Preview for #293 at the exact current target base SHA; review every changed path and ownership classification.
4. Apply #293 only after Gateway #10830's owner action and a fresh GH-022 read-back confirm both `issues:write` and `workflows:write`. Require a normal PR, passing CI, protected merge, and exact manifest/owner-auth read-back.
5. After #275 and #294 merge, retire their exact duplicate refs through GH-005 with current default/head SHAs and post-delete 404 verification. Keep both Task-v1 security refs preserved until #272's runtime-only repair is verified; do not discard them.
6. Run and record the pinned private-source materializer for #136 using an authorized private checkout or approved private runner. Merge PR #296 after exact-head checks pass, retire the superseded branch through GH-005 #10917, materialize the pinned PWA icon bytes, then implement the remaining #148 interactions and browser-level offline/update/quota tests.

## Live operational snapshot — 2026-12-23

> This is the current operational snapshot and supersedes earlier statements in this document that describe live repository state. Historical dated checkpoints above remain unchanged.

### Canonical state and merged work

- Default branch: main; current SHA: 4223076cf555179643ec344b49bd8dabe5179dca.
- Public Pages site: https://mojtaba-arvin.github.io/phdnews-md/.
- PR #395 merged at 64c11f0d1c59dc750e449cb337e27983115b54f9. It advanced Bootstrap to 0.2.25, Gateway to 0.3.3, and merged the component-compatibility matrix, Gateway request schema fixture, and associated tests. Issues #394 and #396 are complete.
- PR #403 merged at d9b6aa4e2cac340240bb1193523ffc5f8189036c. It repaired paginated PR inventory, exact-head generated-PR validation, and preview lifecycle race coverage. Issue #398 is complete.
- PR #407 merged at 4223076cf555179643ec344b49bd8dabe5179dca. It delivered the stable preview validation check contract and closed Issue #406.
- The canonical repository test count is now 1,057. The generated database acceptance report was refreshed in PR #407 and merged to main.
- PR #395, #403, and #407 branches were removed automatically after merge. Repository settings report allow_auto_merge=true and delete_branch_on_merge=true.

### Stable preview validation check contract

Issue #406 is complete. The unprivileged Minimal database preview validation workflow now runs for every pull request. A scope job compares the exact PR base/head SHAs against the repository's preview-relevant path set:
- Relevant changes run the existing full preview validation.
- Non-relevant changes receive a skipped preview job, so the exact preview check context exists rather than remaining absent.
- Missing/invalid SHAs, failed Git diff, or unsafe path scope fail closed; the workflow cannot silently skip when it cannot determine scope.
- The existing push path filter remains in place, and the Repository Policy workflow parses the validation workflow YAML.

PR #407's exact head  ed5ef73fe10bf7e62caac0418934802e410831c5 passed:

PR #408 documentation-only evidence: head ff68d7029a9d075d37c4f3a19835dbc5f6c58a88; scope run 51417085058 reported changed_path_count=1, relevant_path_count=0, run_preview=false; exact check-run preview=skipped and Preview validation scope=success. Repository Policy / PR gate and Canonical Markdown Database / build passed (runs 51417084845 and 51417084830).


- Repository Policy / PR gate: run 51414579014.
- Canonical Markdown Database / build: run 51414578725.
- Minimal database preview validation / preview: run 51414578735.
- Preview scope detected five changed paths, three preview-relevant, and emitted run_preview=true. The full preview validation passed, including the 1,069-page noindex audit.
- The Policy suite passed 1,057 tests, including the new preview-scope tests. The canonical build and pinned-consumer verification also passed.

Post-merge main validation on SHA 4223076cf555179643ec344b49bd8dabe5179dca:
- Repository Policy: run 51416049283, success.
- Minimal database preview validation: run 51416049297, success.
- Minimal database preview Pages deployment: run 51416049245, success.
- The main Pages deployment reported cache_hit=false and changed_path_count=5. This is a cache-miss/full build and is not a warm incremental sample for Issue #392.

The first documentation-only probe, PR #405, did not execute the new preview workflow after the base branch was updated because its head branch still carried the old workflow definition. Its branch is therefore being superseded by a fresh documentation branch created from the current main. PR #408 is the documentation-only proof: preview scope run 51417085058 succeeded with one changed path, zero relevant paths, and run_preview=false. Its exact preview check context is present with conclusion skipped; Preview validation scope is success. PR gate and build also passed on this head.

### PR-specific Pages publication lifecycle

The privileged Minimal database preview Pages deployment workflow is separate from the unprivileged preview validation check. Its pull_request_target runs continue to fail before job creation:
- PR #403 open: run 51396005886; close: run 51405852512.
- PR #405 open: run 51407903009; close: run 51409040427; reopen: run 51409047270.
- PR #405 synchronize: runs 51410552016 and 51411758530.
- PR #405 replacement close/reopen attempts: runs 51416274591 and 51416295140.

These runs ended with startup_failure and zero jobs; they are pre-job runner-startup failures, not renderer assertions or failures of the new preview check. Issue #381 remains open until a real PR preview can be published, updated on synchronize, and removed on close with successful live evidence.

### Current open work

- Issue #381: complete live PR preview Pages open/update/close acceptance. Preserve its associated branch while the privileged runner-startup failure remains unresolved.
- Issue #392: collect 20 genuine successful warm incremental deployments and evaluate p95. Current count remains 0/20; do not create synthetic commits or measurements. Cache misses and full builds do not count.
- Issue #402: enforce validated checks on main. The stable preview check prerequisite is complete through Issue #406, but ruleset enforcement remains blocked on the installed Gateway App receiving Administration:write.
- Issue #375: coordinator for the minimal preview work; keep open while its child acceptance gates remain.
- Issue #404: this live snapshot, delivered by PR #408 and closed on merge.
- Issue #291: bot-authored bootstrap:state pending-work index. It is machine-maintained and must not be edited manually.

### Branch inventory and lifecycle

- main and database-channels are protected; preserve both.
- fix/issue-381-repair-preview-pr-inventory remains while Issue #381's live preview Pages work is open.
- docs/issue-404-final-live-operational-snapshot is the replacement documentation branch for PR #408 and will be removed automatically when that PR merges.
- docs/issue-404-refresh-live-operational-snapshot is the superseded PR #405 branch. Its full snapshot text is retained verbatim in the archived section below. Gateway GH-005 request #14066 rejected DELETE before mutation (BRANCH_CONTENT_NOT_PRESERVED) because the old file blob is not yet on default. After PR #408 merges, retry GH-005 with the post-merge main SHA and lifecycle_disposition=DISCARD plus confirm_unique_content_discard=true; the obsolete blob may be retired, but its text remains archived on main and no useful information is discarded.
- fix/issue-398-repair-paginated-pr-inventory was deleted through Gateway GH-005 request #14012. Four obsolete unique paths were explicitly discarded: .github/workflows/canonical-database.yml, docs/phdnews/content-write-operations.md, migration/reports/database-acceptance.json, and scripts/phdnews_content_write_request.py; the other four branch-specific paths were preserved on main.
- fix/issue-398-repair-paginated-pr-inventory-policy was deleted through Gateway GH-005 request #14013. Two obsolete unique paths were explicitly discarded: migration/reports/database-acceptance.json and scripts/check_pr_commits.py; the other nine branch-specific paths were preserved on main.
- fix/issue-undefined-align-component-compatibility was deleted through Gateway GH-005 request #14014. It was an old main ancestor with zero changed paths and no unique content.
- The superseded Issue #396 branch was deleted through Gateway request #13951; all five changed paths were verified preserved on main.
- The generated state index Issue #291 refreshed at 2026-12-23T19:21:46Z. It reports active Issues #381 and #404, PR #408 open, and unlinked_branches=[]. It also lists both the old PR #405 branch and replacement PR #408 branch under Issue #404 and marks the relationship ambiguous until the old ref is deleted. This is expected after GH-005 request #14066 was rejected before mutation; the index is machine-maintained and must not be edited manually.

All three Issue #398/orphan branch deletions were performed through the target-pinned Gateway GH-005 single-ref path and independently read back as HTTP 404. The batch workflow attempt, Gateway Issue #13999, failed during GraphQL preflight with mutation_attempted=false and changed no refs. The configured owner-standing branch-lifecycle policy allowed the supported single-ref rest.refs.delete path, which completed the three deletions without a batch authorization issue. Later GH-005 request #14066 for the superseded PR #405 branch was rejected with BRANCH_CONTENT_NOT_PRESERVED before mutation because the replacement content was on a PR branch rather than default. Retry only after PR #408 merges and the document is present on main.

### Governance and Gateway boundary

Gateway Issue #13977 read the live protect main ruleset (ID 29878840). It is active for refs/heads/main, has current_user_can_bypass=never, and currently contains only deletion and non_fast_forward. It does not require pull requests or status checks.

Issue #402 therefore remains blocked on the installed Mojtaba Repository Automation GitHub App receiving Administration:write for this repository. The available qualification proves administration:read, not write; no ruleset mutation or direct-push test has been attempted. Do not claim required-at-merge enforcement until the rule is changed through Gateway and the complete ruleset is read back.

The target's Gateway consumer pin is version 0.3.3 at immutable source SHA 8b0b156156411db9cc4ba964e71cbe420a0dc75a. GH-005 branch deletion is operational and verified. A separate GH-020 branch-update permission qualification was rejected by the Gateway qualifier because it does not accept the workflows permission key declared by the live GH-020 API contract; no GH-020 mutation was attempted. The stale PR #405 branch was replaced with a fresh branch from main rather than bypassing the Gateway branch-update policy.

### Next execution order

1. Merge PR #408 after its checks pass; this puts the current and archived snapshots on main and closes Issue #404. Then retry Gateway GH-005 for the old PR #405 branch using the new default SHA with explicit DISCARD confirmation, verify the ref is absent, and confirm PR #408's automatic branch deletion.
2. Complete Issue #381's live PR preview Pages open/update/close acceptance when the privileged runner can start reliably.
3. Accumulate 20 genuine warm incremental deployment samples for Issue #392; report p95 only after the threshold is met.
4. Complete Issue #402 only after the Gateway App has Administration:write and the active ruleset is updated and read back.


## Archived operational snapshot from superseded PR #405 — 2026-12-23 (pre-PR407 merge)

> Historical snapshot captured before PR #407 merged. Retained for audit and provenance; do not treat these values as current. The live operational snapshot above supersedes this section.

### Canonical state and completed changes

- Default branch: `main`; current SHA: `d9b6aa4e2cac340240bb1193523ffc5f8189036c`.
- Public Pages site: [https://mojtaba-arvin.github.io/phdnews-md/](https://mojtaba-arvin.github.io/phdnews-md/).
- [PR #395](https://github.com/mojtaba-arvin/phdnews-md/pull/395) merged at `64c11f0d1c59dc750e449cb337e27983115b54f9`. It advanced Bootstrap to `0.2.25`, Gateway to `0.3.3`, and merged the component-compatibility matrix, Gateway request schema fixture, and associated tests. Issues #394 and #396 are complete.
- [PR #403](https://github.com/mojtaba-arvin/phdnews-md/pull/403) merged at `d9b6aa4e2cac340240bb1193523ffc5f8189036c`. It repaired paginated PR inventory, exact-head generated-PR validation, and preview lifecycle race coverage. Issue #398 is complete.
- PR #395 and PR #403 branches were removed automatically after merge. Repository settings report `allow_auto_merge=true` and `delete_branch_on_merge=true`.

### Verified CI and live deployment

PR #403's exact head `8930d607a9bd2841853f3090ce85766f1ce511ae` passed all three observed check contexts:

| Check context | Meaning | Run |
|---|---|---|
| `PR gate` | Repository Policy | [51403405048](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51403405048) |
| `build` | Canonical Markdown database | [51403405392](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51403405392) |
| `preview` | Minimal database preview validation | [51403405336](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51403405336) |

After merge, the exact main SHA passed:
- Repository Policy: [run 51405848416](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51405848416).
- Minimal database preview validation: [run 51405848374](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51405848374).
- Minimal database preview Pages deployment: [run 51405848376](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51405848376).

The main Pages deployment verified the live site and source SHA `d9b6aa4e2cac340240bb1193523ffc5f8189036c`. Its renderer reported `cache_hit=false`, `changed_path_count=12`, zero historical metric artifacts, and warm incremental samples still at `0/20`; p95 remains pending. This cache-miss deployment is not counted as a warm incremental sample.

The PR-specific Pages lifecycle is not yet end-to-end verified. PR #403's pull-request-target open run [51396005886](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51396005886) and close run [51405852512](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51405852512) both ended with `startup_failure` and zero jobs. The documentation PR #405 also encountered runner startup failures on open [51407903009](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51407903009), close [51409040427](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51409040427), reopen [51409047270](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51409047270), and synchronize [51410552016](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51410552016). These are pre-job runner-startup failures, not renderer/test assertions. Issue #381 remains open until publication, synchronize/update, and close/removal have successful live evidence.

This documentation PR #405 has passed its own exact-head Repository Policy (`PR gate`) and Canonical Markdown Database (`build`) checks on head `d1f2e860c74a68ea02c75abacf0f18a61be1c1c7`:
- Policy run [51410556685](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51410556685): success.
- Canonical build run [51410556729](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51410556729): success.
- The change is documentation-only; the separate `preview` validation check was not triggered by its workflow-level path filter. This check-contract gap is tracked in Issue #406; do not make `preview` an unconditional required check until that issue is complete.

### Current open work

- [Issue #381](https://github.com/mojtaba-arvin/phdnews-md/issues/381): complete live PR preview lifecycle acceptance. Its associated branch remains preserved while this work is active.
- [Issue #392](https://github.com/mojtaba-arvin/phdnews-md/issues/392): collect 20 genuine successful warm incremental deployments and evaluate p95. Current count is `0/20`; do not create synthetic commits or measurements.
- [Issue #402](https://github.com/mojtaba-arvin/phdnews-md/issues/402): require validated checks on main. Ruleset enforcement is not yet configured; Issue #406 is a prerequisite for requiring the `preview` context safely.
- [Issue #406](https://github.com/mojtaba-arvin/phdnews-md/issues/406): make the `preview` check context stable on every PR, with full validation for relevant paths and successful skip for irrelevant paths.
- [Issue #375](https://github.com/mojtaba-arvin/phdnews-md/issues/375): coordinator for the minimal preview work; keep open while its child acceptance gates remain.
- [Issue #404](https://github.com/mojtaba-arvin/phdnews-md/issues/404): this snapshot reconciliation, delivered by PR #405 and closed on merge.
- [Issue #291](https://github.com/mojtaba-arvin/phdnews-md/issues/291) is the bot-authored `bootstrap:state` pending-work index. It is machine-maintained and must not be edited manually.

PR #405 is the only open pull request; no other open PRs remain. Its branch is configured for automatic deletion on merge.

### Branch inventory and lifecycle

- `main` and `database-channels` are protected; preserve both.
- `fix/issue-381-repair-preview-pr-inventory` remains while Issue #381's live preview lifecycle work is open.
- `docs/issue-404-refresh-live-operational-snapshot` is the documentation branch for PR #405 and will be removed automatically when that PR merges.
- `fix/issue-398-repair-paginated-pr-inventory` was deleted through Gateway GH-005 request #14012. Four obsolete unique paths were explicitly discarded: `.github/workflows/canonical-database.yml`, `docs/phdnews/content-write-operations.md`, `migration/reports/database-acceptance.json`, and `scripts/phdnews_content_write_request.py`; the other four branch-specific paths were preserved on main.
- `fix/issue-398-repair-paginated-pr-inventory-policy` was deleted through Gateway GH-005 request #14013. Two obsolete unique paths were explicitly discarded: `migration/reports/database-acceptance.json` and `scripts/check_pr_commits.py`; the other nine branch-specific paths were preserved on main.
- `fix/issue-undefined-align-component-compatibility` was deleted through Gateway GH-005 request #14014. It was an old main ancestor with zero changed paths and no unique content.
- The superseded Issue #396 branch was deleted through Gateway request #13951; all five changed paths were verified preserved on main.
- The generated state index [Issue #291](https://github.com/mojtaba-arvin/phdnews-md/issues/291) refreshed at `2026-12-23T18:51:04Z`: it reports the claimed work items #381 and #404 and `unlinked_branches=[]`. Issue #406 is a new unclaimed backlog item and is not yet represented in that claim index; the index remains machine-maintained.

All three Issue #398/orphan branch deletions were performed through the target-pinned Gateway GH-005 single-ref path and independently read back as HTTP 404. The batch workflow attempt [Gateway Issue #13999](https://github.com/mojtaba-arvin/github-agent-gateway/issues/13999) failed during GraphQL preflight with `mutation_attempted=false`; it changed no refs. The configured owner-standing branch-lifecycle policy allows the supported single-ref `rest.refs.delete` path, which completed all three deletions without a batch authorization issue.

### Governance and Gateway boundary

Gateway Issue #13977 read the live `protect main` ruleset (ID `29878840`). It is active for `refs/heads/main`, has `current_user_can_bypass=never`, and currently contains only `deletion` and `non_fast_forward`. It does not require pull requests or status checks.

Issue #402 therefore remains blocked on the installed `Mojtaba Repository Automation` GitHub App receiving `Administration:write` for this repository. The available qualification proves `administration:read`, not write; no ruleset mutation or direct-push test has been attempted. Do not claim required-at-merge enforcement until the rule is changed through Gateway and the complete ruleset is read back.

The target's Gateway consumer pin is version `0.3.3` at immutable source SHA `8b0b156156411db9cc4ba964e71cbe420a0dc75a`. GH-005 branch deletion is operational and has been verified. A separate GH-020 branch-update permission qualification was rejected by the Gateway qualifier because it does not accept the `workflows` permission key declared by the live GH-020 API contract; no GH-020 mutation was attempted. This did not block PR #403, which was mergeable and passed the current PR check contexts.

### Next execution order

1. Merge PR #405 after its exact-head checks remain green; verify Issue #404 closes and its branch is automatically deleted.
2. Implement Issue #406 so the `preview` check is present and successful for both preview-relevant and documentation-only PRs.
3. Complete Issue #381's live PR preview open/update/close acceptance when the PR-target runner can start reliably.
4. Accumulate 20 genuine warm incremental deployment samples for Issue #392; report p95 only after the threshold is met.
5. Complete Issue #402 only after the Gateway App has `Administration:write` and the active ruleset is updated and read back.


## Live operational snapshot — 2026-12-24 (post-PR #408 merge)

> This is the newest verified operational snapshot and supersedes the 2026-12-23 live snapshot above. Earlier dated checkpoints are retained as historical evidence; do not use their branch counts, open-PR state, or next-step sequence as current.

### Canonical state and recent PRs

- Default branch: `main`, exact current SHA: `143e8de384eefec55c664076948f1849b198ae23`.
- Repository visibility is public; repository-level Auto-merge is enabled.
- PR #408 (`docs(roadmap): finalize live operational snapshot`) merged at this exact main SHA and closed Issue #404.
- PR #405 is closed without merge. Its branch is absent.
- PR #408's replacement branch is absent after merge.
- PR #407 remains the merged delivery for Issue #406's stable preview validation check contract.
- There are currently zero open pull requests.

### Branch inventory at the post-PR #408 baseline

At the captured baseline on main SHA `143e8de384eefec55c664076948f1849b198ae23`, before creating the Issue #409 work branch, the remote branch inventory contained exactly:

| Branch | Current head | Protection | Disposition |
|---|---|---|---|
| `main` | `143e8de384eefec55c664076948f1849b198ae23` | protected | Default branch; retain |
| `database-channels` | `9a0498106f1654a04db8a3051cb113e11186690a` | protected | Retain as the release-channel pointer branch |

The `database-channels` branch is not an abandoned feature branch. Its only branch-specific path relative to the merge base is `channels/preview.json`; its latest commit updates the preview channel to immutable database release `db-82f3ff994589f7d51550b6cf265446b6731db5ec` (source SHA `82f3ff994589f7d51550b6cf265446b6731db5ec`). The branch is protected and intentionally separate from `main`; do not merge or delete it as routine cleanup.

The old Issue #381 inventory branch `fix/issue-381-repair-preview-pr-inventory`, both Issue #404 documentation branches, and the superseded PR #405 branch are absent from the live branch listing. The unique lifecycle regression coverage from the old Issue #381 branch was carried into merged PR #403; the current #381 work is live publication acceptance, not preservation of that old implementation branch. No other unmerged branch content was found in the current two-branch inventory.

### CI and Pages evidence

- PR #408 exact-head Repository Policy / PR gate passed (run [51420217965](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51420217965)).
- PR #408 exact-head Canonical Markdown Database / build passed (run [51419320851](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51419320851)).
- PR #408 preview-scope validation passed (run [51419320769](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51419320769)); it correctly reported one changed path, zero preview-relevant paths, and `run_preview=false`. The exact `preview` check context was present as a successful skip.
- The post-merge Repository Policy run for main commit `143e8de384eefec55c664076948f1849b198ae23` passed (run [51430499564](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51430499564)).
- The latest main Pages deployment remains run [51405848376](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51405848376), which verified source SHA `d9b6aa4e2cac340240bb1193523ffc5f8189036c`. PR #408 changed documentation only, so no newer Pages deployment is expected from that merge. That deployment was a cache miss/full build and is not a qualifying warm incremental sample.
- The latest observed privileged PR Pages lifecycle run for PR #408, [51430498491](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51430498491), ended with `startup_failure`; its job inventory is empty (zero jobs). This is a pre-job runner-startup failure, not a renderer or test assertion. There is no failed job to rerun. Do not claim live PR-preview publication, synchronize refresh, or close cleanup success from this run.

### Current open work and dependency order

- [Issue #381](https://github.com/mojtaba-arvin/phdnews-md/issues/381): complete real PR-preview Pages open/synchronize/close publication and exact-SHA read-back. The remaining blocker is the privileged `pull_request_target` runner startup failure; continue when GitHub can start the job. The unprivileged preview check contract is already complete through #406 / PR #407.
- [Issue #392](https://github.com/mojtaba-arvin/phdnews-md/issues/392): collect 20 genuine successful warm incremental deployments for renderer 0.3.0, then compute nearest-rank p95 and tune only if the 60-second objective is missed. The qualifying count remains 0/20. Do not synthesize commits or no-op deployments.
- [Issue #402](https://github.com/mojtaba-arvin/phdnews-md/issues/402): add required PR and exact successful check rules to the active `protect main` ruleset. This requires the installed Gateway App to receive `Administration:write`; current evidence establishes only `administration:read`. Do not mutate rulesets, bypass Gateway, or claim enforcement until permission is granted and the full ruleset is read back.
- [Issue #375](https://github.com/mojtaba-arvin/phdnews-md/issues/375): MDP coordinator; retain while its required child acceptance gates remain open.
- [Issue #409](https://github.com/mojtaba-arvin/phdnews-md/issues/409): this post-PR #408 snapshot correction; close only after this documentation change merges and the main/branch inventory is re-read.
- [Issue #291](https://github.com/mojtaba-arvin/phdnews-md/issues/291): machine-maintained `bootstrap:state` index. Do not edit it manually.

### Branch and issue lifecycle conclusion

At the post-PR #408 baseline, no unmerged feature or documentation branches remained. During this Issue #409 correction, the only additional ref is the temporary, issue-linked branch `docs/issue-409-reconcile-live-operational-snapshot`, which carries PR #410 and is expected to be deleted automatically after merge. The two long-lived refs are protected and have distinct purposes: `main` is the canonical source and `database-channels` is the immutable release-channel pointer. No Gateway deletion request is warranted for either protected ref. The stale PR #405 and PR #408 documentation refs are already absent, so the previously documented post-merge GH-005 retry is no longer applicable.

The only currently actionable repository-owned work is this documentation reconciliation (#409). The other open items have genuine external or time-accumulation gates and must remain open without fabricated evidence.


## Live operational snapshot — 2026-12-24 (post-PR #410 merge)

> This snapshot supersedes the post-PR #408 snapshot above. The earlier section is retained as historical evidence only.

### Canonical state and recent PRs

- Default branch: `main`, exact current SHA at this snapshot baseline: `1c68d340f3abf1b85251499141efca6b1acecb57`.
- Repository visibility is public; repository-level Auto-merge is enabled.
- PR #410 (`docs(roadmap): reconcile current operational snapshot`) merged successfully at this SHA. Its exact-head PR gate, canonical database build, and preview-scope validation all passed.
- Issue #409 closed automatically after PR #410 merged.
- PR #405 is closed without merge; its branch is absent.
- PR #410's branch `docs/issue-409-reconcile-live-operational-snapshot` is absent after merge (direct ref lookup returned 404).
- There were zero open PRs at this snapshot baseline, before the Issue #411 documentation branch was created.

### Live branch inventory at this snapshot baseline

The complete live remote branch inventory contained exactly:

| Branch | Head SHA | Protection | Disposition |
|---|---|---|---|
| `main` | `1c68d340f3abf1b85251499141efca6b1acecb57` | protected | Default branch; retain |
| `database-channels` | `9a0498106f1654a04db8a3051cb113e11186690a` | protected | Immutable release-channel pointer; retain |

`database-channels` remains intentionally separate from `main` and points to the immutable database preview release through `channels/preview.json`. It is not an abandoned development branch and must not be deleted or merged as routine cleanup. No other unmerged feature or documentation branch remained at this baseline.

### CI and Pages evidence

- PR #410 exact-head Repository Policy / PR gate passed (run [51437326473](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51437326473)).
- PR #410 exact-head Canonical Markdown Database / build passed (run [51437326368](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51437326368)).
- PR #410 preview-scope validation passed (run [51437326389](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51437326389)); the `preview` job correctly skipped for the documentation-only change.
- The post-merge main Repository Policy run [51438919633](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51438919633) completed successfully.
- The privileged PR Pages lifecycle run for PR #410, [51438919362](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51438919362), ended with `startup_failure` and zero jobs. This is a pre-job runner-startup failure, not a renderer assertion. No PR-preview publication, synchronize refresh, or cleanup success can be claimed from it.
- No new main Pages deployment is expected from PR #410 because it changed documentation only. The latest qualifying live site read-back remains the deployment evidence recorded in the historical snapshot above; its cold/cache-miss deployment is not a qualifying warm incremental sample.

### Current open work and dependency order

- [Issue #381](https://github.com/mojtaba-arvin/phdnews-md/issues/381): complete real PR-preview Pages open/synchronize/close publication and exact-SHA read-back. The latest privileged runner failure is run #51438919362 with zero jobs. The unprivileged preview check contract is complete through #406 / PR #407; keep #381 open until live lifecycle publication and cleanup succeed.
- [Issue #392](https://github.com/mojtaba-arvin/phdnews-md/issues/392): collect 20 genuine successful warm incremental deployments for renderer 0.3.0, then compute nearest-rank p95. The qualifying count remains 0/20; do not create synthetic or no-op deployments.
- [Issue #402](https://github.com/mojtaba-arvin/phdnews-md/issues/402): add required PR and exact successful check rules to the active `protect main` ruleset. This requires `Administration:write` for the installed Gateway App; current evidence establishes only `administration:read`. Do not bypass Gateway or claim enforcement before mutation and full ruleset read-back.
- [Issue #375](https://github.com/mojtaba-arvin/phdnews-md/issues/375): MDP coordinator; retain while required child acceptance gates #381 and #392 remain open.
- [Issue #411](https://github.com/mojtaba-arvin/phdnews-md/issues/411): this post-PR #410 snapshot reconciliation; close after the documentation PR merges and the main/branch inventory is re-read.
- [Issue #291](https://github.com/mojtaba-arvin/phdnews-md/issues/291): machine-maintained `bootstrap:state` index; do not edit manually.

### Branch and issue lifecycle conclusion

At the snapshot baseline, all completed feature/documentation branches had been merged or closed and their temporary refs were absent. The only two long-lived refs are protected `main` and protected `database-channels`; both are retained for their distinct canonical-source and release-channel roles. PR #410's temporary branch was absent after merge, so no Gateway deletion request was necessary. No known unmerged branch content was discarded.

The remaining project work is constrained by genuine external execution, time-accumulation, and permission gates. Continue independent work when new evidence or real relevant content changes make it actionable; do not fabricate preview success, performance samples, or administrative permission.


## Live operational snapshot — 2026-12-24 (after ruleset activation; PR #414 open)

> This snapshot supersedes the earlier post-PR #410 snapshot. Earlier entries are retained as historical evidence.

### Main governance state

- Default branch: `main`, baseline SHA before PR #414: `b956e684a84a0f2fe306707830d4e599c0773c45`.
- Active ruleset: `protect main` (ID `29878840`), targeting only `refs/heads/main`.
- The ruleset now requires pull requests and the exact GitHub Actions check contexts `PR gate`, `build`, and `preview`, with strict current-head validation and integration ID `15368`.
- Existing deletion and non-fast-forward protections remain active. The ruleset has no bypass actors and requires zero reviewer approvals. Repository Auto-merge remains enabled.
- Gateway GH-014 updated the ruleset and recorded a successful GitHub GET read-back: [Gateway result #14437](https://github.com/mojtaba-arvin/github-agent-gateway/issues/14437).
- [PR #414](https://github.com/mojtaba-arvin/phdnews-md/pull/414) documents the verified merge contract and removes the workflow-level path filter from `.github/workflows/canonical-database.yml`. This is necessary because an unconditional required `build` context cannot be guaranteed while the workflow itself is suppressed by path filtering.
- Until PR #414 merges, the base-branch workflow definition still has its previous path filter. This snapshot file is included in that existing filter so PR #414 receives the canonical database build check on its exact head. After merge, the workflow will emit the `build` context for every PR; its existing same-repository trust guard remains unchanged.
- The unprivileged preview workflow already emits the `preview` context for documentation-only PRs; its preview job is skipped successfully when preview inputs are unchanged.

### Remaining project work

- [Issue #381](https://github.com/mojtaba-arvin/phdnews-md/issues/381): privileged PR Pages open/synchronize/close lifecycle remains blocked by repeated `startup_failure` runs with zero jobs. No successful publication or cleanup is claimed.
- [Issue #392](https://github.com/mojtaba-arvin/phdnews-md/issues/392): collect 20 genuine successful warm incremental deployments for renderer 0.3.0. The qualifying count remains 0/20; no synthetic or no-op deployments are permitted.
- [Issue #402](https://github.com/mojtaba-arvin/phdnews-md/issues/402): ruleset enforcement is now active and read back. The documentation and stable-build-check PR #414 must merge before the Issue closes.
- [Issue #375](https://github.com/mojtaba-arvin/phdnews-md/issues/375): retain the MDP coordinator while child acceptance gates #381 and #392 remain open.
- [Issue #291](https://github.com/mojtaba-arvin/phdnews-md/issues/291): machine-maintained `bootstrap:state` index; do not edit manually.

### Branch inventory and cleanup

- `main` and `database-channels` remain the two long-lived refs; `database-channels` remains the immutable release-channel pointer and must not be merged into or deleted.
- `chore/issue-402-document-required-check-enforcement` carries PR #414 and is the valid issue-linked branch.
- `docs/issue-402-document-required-check-enforcement` is a temporary superseded branch created before the canonical branch-name validator rejected the `docs/` prefix. Its only change is an intermediate version of the same policy document with incorrect regex escaping; the corrected content is preserved on PR #414. Retire this temporary ref through Gateway after PR #414 merges.
- No other development branch is authorized for deletion without the normal live lifecycle preflight.


## Live operational snapshot — 2026-12-24 (post-PR #414 merge)

> This is the current post-merge baseline and supersedes the earlier pre-merge snapshot. Earlier entries remain historical evidence.

### Main and governance

- Current `main` SHA: `f9126312522c4eefe5e466abc236cd9eb6296c40`.
- PR #414 is merged; Issue #402 is closed.
- Active ruleset `protect main` (ID `29878840`) targets `refs/heads/main`, requires pull requests, and requires strict current-head GitHub Actions checks `PR gate`, `build`, and `preview` (integration ID `15368`).
- Deletion and non-fast-forward protections remain active. There are no bypass actors or reviewer-approval requirements. Repository Auto-merge remains enabled.
- The canonical database workflow no longer has a workflow-level path filter, so the `build` context is emitted for every PR; the same-repository trust guard remains unchanged.

### Branches and repository inventory

- Only the two long-lived refs remain: `main` and `database-channels`. The latter remains the protected release-channel pointer and is not to be merged into or deleted.
- The temporary PR #414 branch and superseded invalid `docs/issue-402-document-required-check-enforcement` branch were retired; the latter's deletion was confirmed through Gateway GH-005.
- There are no open pull requests.
- The machine-maintained Issue #291 state index was regenerated through `.github/workflows/pending-actions-manual.yml`. It reports `active_issues=[]`, `open_pull_requests=[]`, and `unlinked_branches=[]`.

### Remaining acceptance gates

- Issue #381 remains open. Two same-head `pull_request_target` runs for PR #414, [#51521365759](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51521365759) and [#51522079229](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51522079229), ended as `startup_failure`; both returned zero jobs. Gateway GH-002 confirmed the second run's exact workflow path and empty job list. A safe Gateway retry probe was rejected because `POST /actions/runs/{run_id}/rerun` is not in the current REST permission catalog. No privileged preview publication, live read-back, or close cleanup is claimed.
- Issue #392 remains at 0/20 qualifying warm incremental deployments. The post-merge Pages run [#51522079663](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51522079663) succeeded but was a full build with `cache_hit=false`, 1,069 pages rendered, 0 reused, and a p95 result of `pending` with 0/20 samples. It is not a qualifying sample; no synthetic or no-op deployment was created to inflate the count.
- Issue #375 remains the coordinator for #381 and #392. Issue #291 remains the machine-maintained state index and must not be edited manually.

The open issue set is #291, #375, #381, and #392. The state index reports no currently executable agent work; the remaining project work is limited to the two externally gated acceptance conditions above.


## Live operational snapshot — 2026-12-24 (after PR #421 lifecycle acceptance and Gateway cleanup; before PR #419 is opened)

> This snapshot supersedes the post-PR #414 snapshot above. Earlier snapshots are retained as historical evidence. This is the branch-preparation baseline for documentation Issue #419; the documentation branch exists, but its PR has not yet been opened.

### Canonical database and CLI

- Default branch `main` is at `b561c7a64f235c0f7250c5993ec7733dcea489c5`.
- Canonical source of truth: `database/records/` and `database/relationships/`. The top-level `content/` and `relationships/` trees remain preserved migration/extraction evidence and are not the canonical source.
- Latest committed acceptance report: `passed_with_documented_exceptions`; 717 record-family records plus 326 typed relationships (1,043 total), 80 media assets, and 268 taxonomy terms.
- Canonical database validation reports 0 schema errors and 0 reference errors; deterministic `make database-check` passed. The complete repository suite passed 1,061 tests. The consolidated exception inventory has 1 open documented exception (6 accepted, 8 resolved); broader source reconciliation and consumer/runtime acceptance are not implied complete.
- The report retains explicit source-identity boundaries: 204 unresolved GraphQL author projections remain unpromoted; no WordPress database IDs, advertiser identities, campaigns, or tracking telemetry are inferred.
- Canonical CLI capabilities include `list`, `show`, `validate`, authoring commands, case-insensitive `search`, and exact-checked-out-SHA `export`. The 2026-12-20 checkpoint saying search/export were unfinished is historical and superseded by the current implementation and root README.

### Main governance and live GitHub state

- Active rulesets:
  - `protect main` (ID `29878840`) targets only `refs/heads/main`, requires pull requests and strict current-head checks `PR gate`, `build`, and `preview` (integration ID `15368`).
  - `protect database-channels` (ID `30229697`) remains active.
  - `protect immutable phdnews database tags` (ID `30229737`) remains active.
- Main and `database-channels` are protected. Repository Auto-merge and delete-branch-on-merge are enabled.
- PRs #418, #420, and #421 are merged. There were zero open PRs at this snapshot baseline.
- Issue #381 is closed after all three live PR-preview lifecycle paths passed. Issue #402 is closed after ruleset enforcement. Open project issues are #291 (machine-maintained state index), #375 (MDP coordinator), #392 (warm incremental performance evidence), and #419 (this documentation reconciliation).
- Issue #291 is generated by the pending-work workflow; do not edit its body manually.

### PR-preview lifecycle: live acceptance complete

The trusted `workflow_run` dispatcher now resolves the exact same-repository PR and head, builds against the exact trusted main SHA, and independently checks the live PR state before deploy. GitHub's PR API `base.sha` is historical metadata and can remain at the pre-merge SHA; it is validated as a SHA but is not compared with the current main checkout.

- Open publication: PR #421 preview was published and live-read-back verified at [`/previews/pr-421/`](https://mojtaba-arvin.github.io/phdnews-md/previews/pr-421/) against head `34bcac4cec5782e33b15b81677533e6238fa20f9`; run [#51560220322](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51560220322).
- Synchronize update: a subsequent real ADR commit advanced the PR head to `2f6fadb1ed4422ef92153bb164959b2811c54d0c`; the same preview path was rebuilt, and exact-head plus noindex read-back passed; run [#51562215012](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51562215012).
- Close cleanup: after PR #421 merged, the trusted dispatcher removed only `previews/pr-421/` and verified the URL returned HTTP 404; run [#51562838593](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51562838593).
- Issue #381 was closed only after open, synchronize, and close/404 evidence was recorded. Earlier failed close attempts on PRs #418 and #420 exposed and led to fixes for shell continuation, compact JSON parsing, trusted base SHA selection, and historical PR base validation; those failures are superseded by the successful PR #421 lifecycle runs above.

### Branch inventory and Gateway cleanup

The exact live branch inventory at this baseline is:

| Branch | Head SHA | Protection | Disposition |
|---|---|---|---|
| `main` | `b561c7a64f235c0f7250c5993ec7733dcea489c5` | protected | Default branch; retain |
| `database-channels` | `9a0498106f1654a04db8a3051cb113e11186690a` | protected | Immutable release-channel pointer; retain |
| `docs/issue-419-reconcile-readme-and-work-plan` | active issue-linked head (advances with this snapshot) | unprotected | Active documentation branch for Issue #419; retain through its PR |

- Gateway GH-022 qualification: [Gateway Issue #14532](https://github.com/mojtaba-arvin/github-agent-gateway/issues/14532) verified the target Gateway instance, installed App, and required execution path.
- Gateway GH-005 [request #14542](https://github.com/mojtaba-arvin/github-agent-gateway/issues/14542) deleted superseded branch `fix/issue-381-trusted-preview-lifecycle` only after exact four-path blob-SHA equality was proven against replacement PR #418. Result: `transferred_to_open_pr=true`, `changed_paths_preserved=true`, `unique_content_discarded=false`, HTTP 204, and ref read-back HTTP 404.
- Gateway GH-005 [request #14619](https://github.com/mojtaba-arvin/github-agent-gateway/issues/14619) deleted obsolete branch `fix/issue-381` (former closed PR #416) with explicit `DISCARD`. The two branch-unique files contained only superseded resolver/test lines; the other two changed paths were exact blob matches on main. Result: `unique_content_discarded=true`, the discarded paths were recorded, HTTP 204, and ref read-back HTTP 404.
- Temporary PR branches for #418, #420, and #421 were automatically deleted on merge under the repository setting. No unlinked development branch remains; `database-channels` is intentionally retained.

### Remaining work and dependency order

1. [Issue #419](https://github.com/mojtaba-arvin/phdnews-md/issues/419): finish this README/database README/work-plan reconciliation branch, open its PR, run exact-head policy/database/preview checks, merge, and verify the resulting main snapshot.
2. [Issue #392](https://github.com/mojtaba-arvin/phdnews-md/issues/392): qualifying warm incremental Pages deployments remain 0/20. Accumulate only genuine successful cache-hit deployments with relevant content changes and renderer 0.3.0; never create synthetic or no-op commits/deployments to inflate the sample count.
3. [Issue #375](https://github.com/mojtaba-arvin/phdnews-md/issues/375): retain the MDP coordinator while #392 remains open. Child Issue #381 is complete and closed.
4. [Issue #291](https://github.com/mojtaba-arvin/phdnews-md/issues/291): machine-maintained pending-work state; do not edit manually.

The only current branch cleanup candidate has been removed through Gateway. The remaining project gate is the genuine 20-sample performance measurement; it is a time-accumulation requirement, not a reason to manufacture work.


## Live operational snapshot — 2026-12-24 (after PR #422 merge; Issue #423 baseline)

> This snapshot supersedes the immediately preceding operational snapshot. The preceding snapshot is retained as historical evidence of the state before PR #422 was merged. The SHA below is the exact `main` head observed before this documentation follow-up was committed.

### Canonical database and documentation

- Default branch `main` at snapshot time: `549ddb169176d9e1101fb587096a0b602b78535b` (merge commit of PR #422).
- Canonical source remains `database/records/` and `database/relationships/`; top-level `content/` and `relationships/` remain preserved migration/extraction evidence.
- The root README and `database/README.md` now describe the populated canonical database: 1,043 typed records (717 record-family records plus 326 typed relationships), 80 media assets, and 268 taxonomy terms. The latest committed acceptance report records 1,061 passing repository tests, zero schema errors, zero dangling references, and one open documented exception.
- The canonical CLI supports `list`, `show`, `validate`, authoring commands, case-insensitive `search`, and exact-checked-out-SHA `export`. Historical work-plan checkpoints that say search/export are unfinished are superseded, not deleted.
- PR #422 merged at `549ddb169176d9e1101fb587096a0b602b78535b`; its tracking Issue #419 is closed. PR #422 changed the root README, database README, and this work plan.

### Live GitHub state and governance

- Open Issues at this snapshot: #291 (machine-maintained pending-work index), #375 (MDP coordinator), #392 (warm incremental deployment evidence), and #423 (this post-merge snapshot refresh).
- Issues #376–#381 and #419 are closed. Issue #381 is closed only after the real PR-preview open, synchronize, and close-cleanup paths were verified.
- There are no open PRs at the snapshot baseline. PR #421 and PR #422 are merged; PR #421's merge commit is `b561c7a64f235c0f7250c5993ec7733dcea489c5`.
- Active repository rulesets read back from GitHub:
  - `protect main` (ID `29878840`);
  - `protect database-channels` (ID `30229697`);
  - `protect immutable phdnews database tags` (ID `30229737`).
- `main` and `database-channels` are protected. The latter is the intentionally retained release-channel pointer; it is not an abandoned development branch and must not be merged into or deleted.
- Exact branch inventory at the snapshot baseline: `main` (`549ddb169176d9e1101fb587096a0b602b78535b`, protected), `database-channels` (`9a0498106f1654a04db8a3051cb113e11186690a`, protected), and the active Issue #423 branch `docs/issue-423-refresh-post-merge-operational-snapshot` (unprotected, based on the snapshot main SHA). No other development branch was present.
- The empty, accidentally recreated `fix/issue-381-historical-base-validation` ref was deleted through Gateway GH-005 request [#14636](https://github.com/mojtaba-arvin/github-agent-gateway/issues/14636). Gateway verified the exact branch and default-branch SHA, zero changed paths, no unique content, HTTP 204 deletion, and ref read-back HTTP 404. The request used the configured public Gateway and owner-standing branch lifecycle authorization. The earlier duplicate-request attempt was rejected before mutation and was superseded by #14636.
- Issue #291 remains machine-maintained by `.github/workflows/pending-actions-manual.yml`; do not edit its body manually.

### PR-preview lifecycle: live acceptance

- PR #421 open publication: workflow run [#51560220322](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51560220322) succeeded and the exact preview path was live-read-back verified with noindex and the PR head SHA.
- PR #421 synchronize update: workflow run [#51562215012](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51562215012) succeeded after the PR head advanced; the same isolated path was rebuilt and exact-head/noindex read-back passed.
- PR #421 close cleanup: workflow run [#51562838593](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51562838593) succeeded after merge and verified the PR preview path returned HTTP 404.
- PR #422 close cleanup: workflow run [#51565352998](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51565352998) succeeded after merge. The deploy job revalidated the exact main/PR lifecycle state, deployed the complete artifact, and verified the closed PR path was no longer served (HTTP 404). The PR's sticky preview comment was updated to `removed`.
- The earlier failed PR #418/#420 close attempts exposed the resolver defects that were fixed in PRs #420 and #421. They are superseded by the successful live lifecycle evidence above.

### Warm incremental deployment measurement

- Issue #392 remains at 0/20 qualifying samples for renderer 0.3.0.
- The latest stable-main Pages build at this snapshot was run [#51562672658](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51562672658): `build_mode=full`, `cache_hit=false`, 1,069 pages rendered, zero reused, 1.6593 seconds renderer elapsed time. The cache miss was caused by non-incremental inputs including ADR-009, lifecycle code/tests, and the acceptance report. This is not a qualifying warm incremental sample.
- The subsequent PR-close deployment run #51565352998 was lifecycle cleanup, not a qualifying content-change sample. It must not be counted toward #392.
- Do not create synthetic commits, irrelevant edits, or no-op deployments to increase the sample count. Count only genuine successful cache-hit incremental deployments with relevant changed paths, the same renderer version, and live verification. Report build/deploy queue delays separately from active runner time.

### Remaining work and dependency order

1. [Issue #423](https://github.com/mojtaba-arvin/phdnews-md/issues/423): record this post-PR #422 snapshot, merge it through the normal PR gate, and verify the resulting main SHA and generated pending-work index.
2. [Issue #392](https://github.com/mojtaba-arvin/phdnews-md/issues/392): accumulate 20 genuine qualifying warm incremental deployments and tune only if the measured nearest-rank p95 misses the 60-second objective. This is a real-world evidence accumulation gate, not permission to manufacture deployments.
3. [Issue #375](https://github.com/mojtaba-arvin/phdnews-md/issues/375): retain the MDP coordinator while #392 remains open. Child Issues #376–#381 are complete and closed.
4. [Issue #291](https://github.com/mojtaba-arvin/phdnews-md/issues/291): machine-maintained pending-work index; do not edit manually.

The only intentionally long-lived non-main branch is the protected `database-channels` release pointer. The remaining project gate after this documentation follow-up is the genuine 20-sample performance measurement.


## Live operational snapshot — 2026-12-25 (before Issue #433 merge)

> This snapshot supersedes the 2026-12-24 operational snapshot below. It records the exact live state observed on 2026-12-25 before the documentation PR for Issue #433 is opened. Historical migration and operational checkpoints are retained unchanged.

### Canonical database and acceptance evidence

- The canonical source remains `database/records/` and `database/relationships/`; the top-level `content/` and `relationships/` trees remain preserved migration/extraction evidence.
- The committed acceptance report `migration/reports/database-acceptance.json` reports **1,043 typed records** (717 record-family records and 326 typed relationships), 80 media assets, and 268 taxonomy terms.
- The report records **1,066 passing repository tests**, zero canonical schema errors, zero dangling references, one open documented exception, and overall status `passed_with_documented_exceptions`.
- The canonical CLI supports `list`, `show`, `validate`, authoring commands, case-insensitive `search`, and exact-checked-out-SHA `export`. Older work-plan checkpoints that describe search/export as unfinished are historical.
- The root README and `database/README.md` now state the acceptance report's current 1,066-test count; the report itself remains the source of truth.

### Exact live GitHub state

- Default branch `main`: `8b7eb50a38313247fba7c7a1e2e7a000a8f5443c` (commit `feat(content): classify content request issues (#432)`).
- At this pre-PR baseline, there were **zero open PRs**. Issue #433 owns this documentation reconciliation and its issue-linked branch is active; its PR will be created after the content is validated.
- Open Issues:
  - [#392 — warm incremental Pages deployment p95](https://github.com/mojtaba-arvin/phdnews-md/issues/392): deferred, non-blocking operational evidence accumulation; qualifying samples remain 0/20. Count only genuine cache-hit incremental deployments from relevant content changes. Do not manufacture commits or no-op deployments.
  - [#291 — Bootstrap pending-work state](https://github.com/mojtaba-arvin/phdnews-md/issues/291): machine-maintained state index; never edit or close it manually. Its latest generated payload records empty active-issue, open-PR, and unlinked-branch collections.
  - [#433 — refresh acceptance count and live status snapshot](https://github.com/mojtaba-arvin/phdnews-md/issues/433): this documentation-only reconciliation, to close after its PR is merged and verified.
- The Minimal Database Preview coordinator [#375](https://github.com/mojtaba-arvin/phdnews-md/issues/375) is closed as completed. Its child implementation Issues #376–#381 are complete; #392 remains separate and non-blocking.
- Complete branch inventory at the baseline:
  - `main` — `8b7eb50a38313247fba7c7a1e2e7a000a8f5443c`, protected default branch; retain.
  - `database-channels` — `9a0498106f1654a04db8a3051cb113e11186690a`, protected operational release-channel branch; retain.
  - `docs/issue-433-refresh-database-status` — issue-linked documentation work branch; retain through its PR, then allow normal auto-delete after merge.
- The `database-channels` branch currently contains `channels/preview.json`, pointing to immutable release `db-82f3ff994589f7d51550b6cf265446b6731db5ec`. It is not a development branch. `channels/production.json` is not present at this snapshot; the release workflow creates/updates that pointer only when at least one published article is eligible. Do not infer a production promotion or modify the channel branch as part of this documentation task.
- Active repository rulesets read back from GitHub:
  - `protect main` (ID `29878840`): pull-request-only changes and strict required check contexts `PR gate`, `build`, and `preview`.
  - `protect database-channels` (ID `30229697`): deletion and non-fast-forward updates prohibited.
  - `protect immutable phdnews database tags` (ID `30229737`): `db-*` tags cannot be updated or deleted.
- Auto-merge is enabled at repository level. Do not bypass rulesets or write directly to `main`.

### Actions and verification evidence

- The latest pending-work index refresh, [run #51705280377](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51705280377), completed successfully on the exact `main` SHA above and refreshed Issue #291.
- The latest observed `PR gate` check on the current main SHA completed successfully in [run #51674219656](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51674219656).
- The trusted PR-preview lifecycle completed successfully in [run #51674254330](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/51674254330); the repository's exact-head preview and policy evidence remain governed by the active required checks.
- No new release, Production promotion, or warm-incremental performance sample was created for this documentation work.

### Remaining work and dependency order

1. **Issue #433:** merge this README/work-plan reconciliation through the normal PR gate, verify the resulting main SHA, and read back the regenerated pending-work index; then close #433.
2. **Issue #392:** retain as deferred, non-blocking work until 20 genuine qualifying warm incremental deployments exist and the 60-second p95 objective can be evaluated. No artificial activity is authorized or needed.
3. **Issue #291:** retain as the machine-maintained Bootstrap index; workflow-owned only.
4. **No other agent-executable backlog item was identified** at this snapshot. The protected `database-channels` branch is intentionally retained, not cleanup debt.

The repository is software-complete for the delivered canonical database and Minimal Database Preview scope, with the documented migration exception and the separate deferred #392 performance measurement remaining visible. This snapshot does not claim that all source-reconciliation or future consumer/runtime work is complete.


## Live operational snapshot — 2026-12-26 (PR #448)

PR #448 merged at `b2914786f11e13cd03058457fd9a8df9a856cba4`. The canonical database promotion/read-back and all 1,086 tests passed. The repository has only `main` and protected `database-channels` branches; superseded feature branches were removed through Gateway. W3 database operations and W4 consumer contract are complete. Remaining follow-ups are Issue #427's accepted author-identity source exception and Issue #392's non-blocking 0/20 warm incremental Pages measurement. The latest Pages run was a cold build and is not a qualifying sample.


## Live operational snapshot — 2026-12-28 (after PR #464)

> This snapshot supersedes the 2026-12-26 operational snapshot above. The baseline main SHA is the verified merge commit for PR #464; this documentation-only reconciliation is delivered through Issue #465. Historical checkpoints remain intact.

### Canonical database and acceptance evidence

- Canonical source remains `database/records/` and `database/relationships/`; top-level `content/` and `relationships/` remain preserved migration/extraction evidence, not the canonical source.
- The committed `migration/reports/database-acceptance.json` reports **1,043 typed records**: 717 record-family records and 326 typed relationships; 80 media assets; and 268 taxonomy terms.
- The consolidated acceptance checks report **1,098 passing repository tests**, zero canonical schema errors, zero reference errors, zero body-link errors, and a passing deterministic rebuild (`make database-check`). Overall status remains `passed_with_documented_exceptions`; the exception ledger records 6 accepted, 1 open, and 8 resolved exceptions.
- Taxonomy draft validation is **268/268** schema-valid documents, with zero document errors, duplicate stable IDs, duplicate URI locators, unresolved internal references, or wrong-type references.
- Taxonomy membership reconciliation resolves **691/691** edges. Ambiguous, duplicate, unavailable, unresolved, and wrong-type dispositions are all zero. URI locators remain Build-evidence locators only; they are not WordPress IDs or foreign keys. No taxonomy records were promoted by this validation.
- Media evidence records three missing exact source variants and three verified same-identity fallbacks; no WebP-only fallback is used. Canonical media records still contain no local filesystem locators.
- Explicit source boundaries remain visible: 204 unresolved GraphQL author projections, zero verified WordPress database IDs, zero discussion-author joins by name, and the AD13 active-placement confirmation remains unavailable. Do not infer identity or placement from names, URLs, or incomplete projections.

### Exact live GitHub state

- Default branch `main` baseline: `105692342dbe3eee7d84b3e093b7d7127257c469` (merge commit for PR #464).
- [PR #464](https://github.com/mojtaba-arvin/phdnews-md/pull/464) merged at 2026-12-28 05:25:26Z. [Issue #463](https://github.com/mojtaba-arvin/phdnews-md/issues/463) closed as completed. Its development branch `chore/issue-463-update-shared-template` was deleted and the deletion was verified.
- The PR applied the Gateway-approved Bootstrap v1.1.4 managed baseline. The consumer request-schema fixture is pinned to the exact Gateway runtime SHA that executed the successful v1.1.4 Preview/Apply; this schema runtime pin is independent from the consumer Skill/config lock.
- At the post-#464 baseline, the only branches were protected `main` and protected `database-channels`. The latter remains the operational release pointer and is not disposable. The current Issue #465 documentation branch is `docs/issue-465-reconcile-current-status`, created from the baseline main SHA above; it must be removed after its PR merges.
- Open issue/PR records at this snapshot: [#291](https://github.com/mojtaba-arvin/phdnews-md/issues/291) (workflow-maintained pending-work state) and [#392](https://github.com/mojtaba-arvin/phdnews-md/issues/392) (deferred warm-incremental evidence) remain issues; [#465](https://github.com/mojtaba-arvin/phdnews-md/pull/465) is the open documentation PR converted from Issue #465. Issue [#427](https://github.com/mojtaba-arvin/phdnews-md/issues/427) is closed as `not_planned` / out of scope; its underlying author-identity source boundary remains documented, but #427 is not an open task.
- The only open PR is [#465](https://github.com/mojtaba-arvin/phdnews-md/pull/465), the documentation PR converted from Issue #465, based on `docs/issue-465-reconcile-current-status`. Squash Auto-merge is enabled and is waiting for the required PR gate, build, and preview checks on the exact head.
- The pending-work index was regenerated at 2026-12-28 05:27:17Z after the Issue #465 branch was created. It reports Issue #465 as active/claimed/matched on `docs/issue-465-reconcile-current-status`, with no unlinked branches. It does not yet list the open PR because the snapshot predates PR #465, opened at 05:27:43Z. Issue #291 is machine-maintained; do not edit its generated payload manually. Re-read it after PR #465 merges and the Issue #465 close event completes.

### Actions and Gateway evidence

- The PR #464 head passed the required **PR gate**, **build**, and **preview** checks. The final canonical-database build run was [#52230375590](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/52230375590); the policy run was [#52230375512](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/52230375512); branch-name enforcement was [#52230375510](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/52230375510); and minimal database preview validation was [#52230375516](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/52230375516). All completed successfully on the exact PR head.
- Gateway GH-021 Preview request [#18270](https://github.com/mojtaba-arvin/github-agent-gateway/issues/18270) checked Bootstrap v1.1.5 and returned `DESTINATION_BRANCH_POLICY_UNSUPPORTED` with `no_writes=true`. The conflict is the destination-owned `docs/branch-naming-policy.md`, whose content differs from the path treated as source-owned by Bootstrap v1.1.5. No target files were changed by that Preview. Do not remove, rename, or overwrite the repository's policy file to bypass the defect; v1.1.4 remains the safe merged update until the upstream Preview contract is corrected.
- The post-#464 pending-work index refresh succeeded in [run #52231585285](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/52231585285). It generated the active Issue #465 / branch claim recorded above; its snapshot predates PR #465 opening.

### Remaining work and dependency order

1. **Issue #465:** merge this README/work-plan reconciliation through the normal PR gate, verify the resulting main SHA, and read back the regenerated Issue #291 pending-work index; then close #465 and verify the documentation branch is deleted.
2. **Issue #392:** retain as deferred, non-blocking evidence accumulation at 0/20 qualifying warm incremental Pages deployments. Only genuine cache-hit incremental deployments count; do not manufacture commits, content changes, or no-op deployments.
3. **Issue #291:** retain as the workflow-owned pending-work index. Never edit or close it manually.
4. **Issue #427:** remains closed as not planned/out of scope. Preserve the author-identity source limitation in the acceptance evidence; do not reopen it or infer missing IDs.

No other agent-executable backlog item was identified in the post-#464 repository state. The protected `database-channels` branch is intentionally retained, not cleanup debt.


## Post-merge verification — 2026-12-28 (after PR #467)

> This is the latest operational snapshot and supersedes the pre-merge state in the preceding section. Baseline main SHA: `06883aedb33a4af9e911f434655ac25039edf18d`, the verified squash-merge commit for PR #467. This snapshot is delivered by the Issue #468 documentation follow-up; previous snapshots are retained as history.

### Completed GitHub lifecycle

- [PR #467](https://github.com/mojtaba-arvin/phdnews-md/pull/467) merged at 2026-12-28 05:41:27Z. [Issue #466](https://github.com/mojtaba-arvin/phdnews-md/issues/466) closed as completed at 05:41:29Z.
- [PR #465](https://github.com/mojtaba-arvin/phdnews-md/pull/465) was closed unmerged as superseded because it had converted its own tracking issue and therefore failed the repository's issue-object branch-name policy. No changes were lost.
- Gateway GH-005 request [#18336](https://github.com/mojtaba-arvin/github-agent-gateway/issues/18336) successfully deleted `heads/docs/issue-465-reconcile-current-status`. Gateway result run [#52233286624](https://github.com/mojtaba-arvin/github-agent-gateway/actions/runs/52233286624) confirms: expected-SHA guard true; deletion accepted (HTTP 204); read-back returned 404; replacement PR #467 content preserved; README and work-plan blob SHAs matched exactly; zero unique content discarded.
- Final branch inventory after PR #467: protected `main` at `06883aedb33a4af9e911f434655ac25039edf18d` and protected `database-channels` at `59bc8507947f6ab3e74567b65cb6201cd8050ec7`. No development branches or unlinked branches remain.

### Generated pending-work index

- The workflow-generated [Issue #291](https://github.com/mojtaba-arvin/phdnews-md/issues/291) payload was read back after PR #467 merged and Issue #466 closed.
- Generation timestamp: `2026-12-28T05:41:55.214468Z`; successful refresh run: [#52233538540](https://github.com/mojtaba-arvin/phdnews-md/actions/runs/52233538540).
- The generated state reports `active_issues=[]`, `open_pull_requests=[]`, and `unlinked_branches=[]`; coverage for branches, issues, and pull requests is true.
- Issue #291 remains workflow-maintained. Do not edit its generated JSON payload or close the index issue manually.

### Current acceptance evidence

- The latest committed acceptance report remains at **1,043 typed records** (717 record-family records and 326 typed relationships), 80 media assets, and 268 taxonomy terms.
- The canonical test suite reports **1,098 passing tests**; schema errors, reference errors, and body-link errors are zero. Deterministic database rebuild remains passing.
- Taxonomy draft validation is 268/268; membership reconciliation is 691/691 with zero ambiguous, duplicate, unavailable, unresolved, or wrong-type edges.
- The exception ledger remains 6 accepted, 1 open, and 8 resolved. Source boundaries remain explicit: 204 unresolved GraphQL author projections, zero verified WordPress database IDs, no name-based author joins, AD13 active placement unconfirmed, three missing exact media variants, and three verified same-identity fallbacks.
- Issue #427 remains closed as `not_planned` / out of scope; preserve the author-identity limitation as evidence, not an actionable issue.
- Issue #392 remains deferred and non-blocking at 0/20 qualifying warm incremental Pages samples. Only genuine cache-hit incremental deployments count.

### Final disposition

- All known agent-executable work identified in this repository has been completed and merged.
- Protected `database-channels` is intentionally retained as the release pointer.
- The only remaining open follow-ups are the workflow-maintained pending-work index (#291) and the explicitly deferred evidence accumulation in #392; neither is an uncompleted implementation task.
- Issue #468 exists solely to merge this final post-merge documentation snapshot and must be closed after its PR merges and the pending-work index is read back again.
