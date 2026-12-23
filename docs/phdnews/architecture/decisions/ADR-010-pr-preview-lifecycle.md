# ADR-010: Composite pull-request previews on GitHub Pages

- **Status:** Proposed for implementation
- **Date:** 2026-12-23
- **Decision owner:** Repository owner
- **Related work:** ADR-009, Issues #380 and #381

## 1. Context

The stable Minimal Database Preview (MDP) is live at `https://mojtaba-arvin.github.io/phdnews-md/`. A reviewer also needs to inspect the exact database content proposed by an eligible pull request before merging it.

GitHub Pages publishes a complete static artifact. Publishing an artifact containing only one PR would erase the stable preview and every other PR preview. The system therefore needs a composite artifact that can be updated and recovered safely.

The preview is public by design. Its pages must remain non-indexable, but noindex is not access control. Only same-repository pull requests are eligible in this first iteration.

## 2. Decision

The deployed composite site remains a public, read-only review surface. Every PR path is subject to the same fail-closed noindex audit as the stable preview; no confidential data or credentials may enter the artifact.

Use one GitHub Pages site with these paths:

- Stable default-branch preview: `/phdnews-md/`
- PR preview: `/phdnews-md/previews/pr-<number>/`

The complete Pages artifact is composed from:
1. the latest stable main-branch preview;
2. one isolated directory for each eligible open same-repository PR.

A PR update replaces only its own directory. A close/merge event removes only that PR directory. A main-branch deployment replaces the stable root while preserving all still-current PR directories.

GitHub is the source of truth for PR state and exact head SHAs. The composite Pages artifact is a disposable deployment product, not a second database or authoritative state store.

## 3. Trust boundary: render PR data, never execute PR code

The PR lifecycle is driven by `pull_request_target` so the workflow definition and orchestration code come from the trusted base branch. The workflow must never check out and execute PR-provided scripts, workflow files, Makefiles, package manifests, or dependencies.

For each eligible same-repository PR:

1. Read the current PR number, state, head SHA, and base SHA from the GitHub API.
2. Fetch the exact PR head as an inert Git object; verify the fetched ref still equals the event/API head SHA.
3. Compute Git's clean merge tree for the exact current base SHA and PR head SHA. If the PR merge has conflicts, fail closed rather than publish a misleading preview.
4. Create a temporary worktree at trusted `main`'s exact base SHA, then overlay only allowlisted data paths from that merge tree. This preserves unrelated main updates while keeping all executable files from trusted `main`.
5. Install dependencies only from trusted `main`'s pinned `requirements-preview.txt`.
6. Allowlist the complete normalized `content/` tree (including icons, menus, media and site settings), canonical records/relationships, PhDNews schemas, approved fonts, and declared generated/legacy media paths. Never import PR workflow files, scripts, build configuration, or dependency manifests.
7. Reject symlinks, submodules, path traversal, executable data files, and unsupported archive entries.
8. Render the merged PR data with the trusted renderer and audit the result before composition.

This makes the PR content the input being reviewed while keeping executable code, dependencies, and deployment credentials outside the PR trust boundary. Fork PRs are excluded entirely; they receive no deployment credentials, secrets, cache write access, or Pages write permission.

The initial eligible input set includes the complete normalized `content/` tree (including icons, media assets, menus, themes, and site settings), canonical `database/records/` and `database/relationships/`, PhDNews schemas, approved Vazir fonts, generated content-media fallbacks, and the declared legacy source assets required by the renderer. Code-only PRs may receive an unchanged database preview; the merged data snapshot is unchanged, so the incremental renderer can reuse all generated pages. A PR that changes both code and data is rendered with the trusted main renderer; the PR's renderer implementation itself is never executed.

## 4. Composite artifact and recovery

All Pages deployments—main updates and PR lifecycle events—must share one repository-wide concurrency group. The lock covers restore, composition, exact-state revalidation, artifact upload, deployment, and live read-back. Do not serialize only the final deploy step: two builds from the same prior composite can otherwise race and erase each other's changes.

The previous successful complete `github-pages` artifact is the starting composite. Retain that Pages artifact for 90 days so a later event can recover the current composite without a separate state service or branch.

The build job:
- downloads the latest completed workflow run whose Pages deployment step succeeded, then recovers that run's complete Pages artifact;
- verifies the artifact identity and expected archive structure before extraction;
- replaces the stable root on a main update, or updates/removes only the requested PR subtree on a PR lifecycle event;
- reconciles the set of PR paths against the current list of open, eligible same-repository PRs;
- audits the entire final artifact, not only the changed subtree;
- uploads one complete Pages artifact.

If the previous Pages artifact is missing, expired, corrupt, or fails validation, rebuild the complete composite from the current main SHA and all open eligible PR head SHAs. Do not deploy a partial reconstruction. Incremental caches may accelerate this recovery but are never treated as authoritative state.

The composite artifact must not contain cache manifests, raw database exports, JSON/XML machine state, deployment credentials, or hidden operational metadata. The PR identity and source/base SHAs are visible in the preview's HTML build-information surface, one sticky PR comment, and the workflow summary.

## 5. Incremental performance

Use two cache layers outside the Pages artifact:

- The stable-root cache remains keyed by the trusted renderer/config fingerprint and is incrementally updated from the main-branch before/after SHAs.
- Each PR has an isolated output/state cache keyed by PR number, renderer fingerprint, exact base SHA, and head SHA. A restore prefix may reuse the same PR's prior head only when the base SHA and renderer fingerprint still match; the renderer then rebuilds only pages affected by the merge-tree diff.
- A base-SHA or renderer-fingerprint change invalidates that PR cache and causes a cold build. A cache miss is a normal full-build path, not a deployment failure.
- PR open/synchronize/reopen events rebuild only the affected PR subtree; close/merge events remove only that subtree. Main deployments replace the stable root and preserve other PR subtrees.
- If the previous Pages artifact is unavailable or invalid, rebuild the stable root and all eligible open PR previews from GitHub state. Cache state is an optimization, never the source of truth.
- Every PR preview index embeds its exact PR number, head SHA, base SHA, and renderer version in inert data attributes. Before publication, compare the complete artifact inventory with GitHub's live open same-repository PR inventory. A main-branch update rebuilds all previews whose base SHA changed; a PR event may incrementally replace only that PR when every other preview is current. Missing, stale, malformed, or unexpected preview state triggers a clean reconstruction of all eligible PR previews.
- Save per-PR cache state only after the isolated renderer output passes its audit. Save the complete Pages artifact only after the final composite passes the full noindex/security audit.

The Pages artifact remains complete on every deployment. Incremental work happens before artifact packaging; never assume Pages can patch files in place.

## 6. Event and freshness lifecycle

Handle same-repository PR events: `opened`, `synchronize`, `reopened`, and `closed` (including merged PRs).

Before deployment, re-read GitHub state:
- for an open PR preview, its current state must still be open and its current head SHA must equal the rendered head SHA;
- for a close/merge cleanup event, the PR must still be closed/merged;
- for a main update, the current default-branch head must equal the rendered main SHA.

If a synchronize event is superseded by a newer head, or a close event races with a reopen, refuse the stale composite and let the newest event reconcile it. Duplicate and out-of-order events must be idempotent.

A failed build, audit, upload, deployment, or live read-back must leave the previous Pages deployment available. Never publish a partial artifact.

## 7. Permissions and workflow separation

- Build/orchestration job: `contents: read`, `pull-requests: read`, and `actions: read` only.
- Deploy job: `pages: write` and `id-token: write`, plus only the read permissions required for the final freshness check.
- PR code is never executed in a job with write permissions.
- Do not use `pull_request_target` with checkout or execution of PR-provided code.
- The Pages artifact is transferred between jobs through the supported Pages artifact format.
- Pin all Actions to full immutable commit SHAs.

The PR workflow should publish a concise check/summary containing the exact repository, PR number, head SHA, base SHA, renderer version, preview URL, artifact digest, and deployment result.

## 8. No-index and output safety

Run `scripts/audit_phdnews_preview.py` over the complete composite artifact after all overlays and deletions. Every root and nested HTML page must pass the same robots-meta and active-markup checks as the stable preview.

Only one root `robots.txt` and one root `.nojekyll` are needed. Do not copy nested copies from an individual renderer output into the PR subtree. The host-root robots policy must continue to allow crawler access so compliant crawlers can read the noindex directive.

No preview may contain secrets or confidential records. The PR preview is public and non-indexable, not private.

## 9. Required tests

Test the composite/lifecycle helper and workflow contracts for:

- two or more active PR previews surviving an update to only one PR;
- a PR synchronize event replacing only that PR's subtree;
- close/merge removing only the matching subtree;
- main preview replacement preserving all still-open PR previews;
- simultaneous updates serialized across main and PR events;
- out-of-order synchronize and close/reopen races;
- exact head/base SHA revalidation immediately before deployment;
- missing previous artifact causing full reconstruction;
- corrupt or incomplete previous artifact refusing deployment;
- cache hit reuse, cache miss rebuild, stale cache rejection, and closed-PR cache pruning;
- same-repository eligibility and fork exclusion;
- PR symlink/submodule/path traversal rejection;
- the full composite noindex audit;
- deployment failure leaving the previous site available.

## 10. Rollout

1. Implement and unit-test the composite state/recovery helper.
2. Extend the stable main workflow to preserve PR subtrees and retain the Pages artifact for 90 days.
3. Add the trusted-data-only same-repository PR lifecycle workflow.
4. Test with two concurrently open PRs, synchronize one, close the other, and verify all unaffected paths survive.
5. Verify the exact deployed PR URL, noindex directives, and source SHA by live read-back.
6. Only then enable automatic PR preview deployment for all eligible same-repository PRs.

## 11. Non-goals

- Fork PR previews.
- A private or authenticated Pages site.
- A separate database, control plane, state branch, Cloudflare account, or external hosting service.
- Executing PR-specific renderer/frontend code.
- Reproducing the production site or building a full CMS frontend.
