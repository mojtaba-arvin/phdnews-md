# Gateway operation routing for agents

## Two separate Gateway capabilities

Bootstrap distributes two different capabilities. Do not treat them as one installation:

1. **Target-local task-v1** is the read-only workflow and fixed scripts installed in the target repository. Its task allowlist is exactly `inspect`, `test`, and `build`; it runs on that repository's own Actions Runner with `contents: read` and no Gateway App credentials. It is not a repository-administration API.
2. **Central Gateway control plane** is the operator's GitHub Agent Gateway repository, Issue Inbox workflows, GitHub App, and operation registry. Privileged GitHub API operations execute here using a short-lived installation token scoped to the exact target. The target receives no Gateway private key, JWT, installation token, PAT, or privileged workflow.

The template's initialization workflow is also Gateway-orchestrated: the Gateway verifies the human administrator and dispatches the target-owned initialization workflow. This requires the operator's Gateway App to be installed on the destination repository. GitHub template creation does not copy App installations or Gateway credentials.

The central control plane is not automatically installed as a ChatGPT tool, MCP server, or connector. In ChatGPT, the supported path is the authenticated GitHub integration creating and reading Issues in the configured Gateway repository.

## ChatGPT / GitHub Connector procedure

Follow these steps for each privileged operation. Do not invent a direct connector capability or assume that a Gateway repository is configured merely because this document exists.

1. **Choose the path by operation.** Use the connected GitHub integration for ordinary Issue/PR collaboration and any supported routine operation. If the requested operation is not exposed by the active connector, or the user explicitly requires Gateway, use the central Gateway Issue Inbox. Do not route privileged operations through task-v1.
2. **Resolve the configured Gateway locator.** Obtain the exact `GATEWAY_REPOSITORY=OWNER/REPOSITORY` from explicit operator/session configuration. Never guess, silently use the upstream author's repository, or substitute a remembered example. If no exact locator is available, stop before any Inbox write and ask for that one missing locator.
3. **Verify privacy and qualify the exact instance before submission.** For Bootstrap adoption, use GH-022 `gateway.instance.qualify` with the exact operator config and target repository before invoking the child Skill. Require the returned Gateway ID/SHA/Skill version, App ID, target ID, installation ID, and explicit minimum permission map to match. A public Gateway may qualify only a target positively verified as `public`. If either visibility is unknown, the target is private/internal/inaccessible, or the Gateway is not the configured instance, stop. Use an explicitly configured private Gateway for private targets; never send private target metadata to a public Inbox.
4. **Verify eligibility and capability.** Confirm that the exact target is included in this Gateway App installation and that the operation-specific App permissions are granted. Read the live capability summary and `gateway/api_contract.py` from the configured Gateway's current default branch. Confirm the exact operation name and parameters. The catalog describes upstream implementation; it does not prove that this fork's App permissions or installation are configured.
5. **Submit exactly one request Issue.** The authenticated GitHub actor must be in the Gateway fork's `.github/control-plane-policy.json` `trusted_actor_ids`. Create one Issue in the configured Gateway repository:
   - Title: `[Gateway Request] <operation> — <OWNER/REPOSITORY>`
   - Body: the literal marker `gateway-request:v1` on the first line, followed by raw JSON (not a fenced code block).
   - Required JSON keys only: `schema_version`, `request_id`, `operation`, `target`, `params`.
   - Use a new unique 8–128 character `request_id`; never add `requested_by`, actor identity, URL, host, token, private key, or credentials. A numeric App ID is allowed only as non-secret identity metadata inside GH-022 `params.instance_config`.
6. **Read the asynchronous result.** Read the Issue and its comments from the configured Gateway repository. Match both `gateway-preview:v1` and `gateway-result:v1` to the exact `request_id`. Issue creation, preview, and Apply dispatch are not operation success. If no terminal result is available yet, leave the request pending and continue checking the same Issue; do not create a duplicate request.
7. **Verify target state.** Require a terminal `status: ok` and inspect the returned operation, target, request ID, and verification data. Independently read the target resource after a mutation when the connector exposes the read. For workflow dispatch, correlate the exact target run and verify its terminal conclusion. If Apply fails after a write may have reached GitHub, inspect target state before retrying.
8. **Close the audit loop.** Keep the Gateway Issue as the audit record. After reviewing and verifying the result, the original requester may comment exactly `/gateway ack`; this is optional and is not a deletion command.

If the active GitHub integration cannot create/read Issues in the configured Gateway repository, the Inbox transport is unavailable in this session. Report that exact limitation; do not claim the Gateway was invoked, and do not silently substitute a direct API/CLI mutation.

## GH-022 — Gateway instance qualification

Use `gateway.instance.qualify` before Bootstrap consumes Gateway-owned files or performs a later operation. It is a read-only identity/installation check, not an adoption operation.

The request target must be the exact destination repository. Its params must contain the complete, non-secret operator instance config and an explicit minimum permission map:

```json
{
  "instance_config": {
    "schema_version": 1,
    "gateway_repository": "OWNER/GATEWAY",
    "gateway_repository_id": 123456,
    "gateway_app_id": 123456,
    "gateway_ref": "FULL_40_CHARACTER_COMMIT_SHA",
    "gateway_visibility": "public",
    "gateway_skill_version": "0.1.0-dev.10"
  },
  "required_permissions": {
    "contents": "read"
  }
}
```

Validate this object against the Gateway's `schemas/gateway-instance-config-v1.schema.json`. Do not include an installation ID, token, private key, JWT, or any other credential. The protected Gateway workflow supplies the App ID and installation ID from its token-mint step; the exact-target installation token verifies the repository scope. Require top-level `status: ok` and `data.qualification.status: GATEWAY_INSTANCE_QUALIFIED`, then compare the returned identities and permission map. Every failure, mismatch, or non-terminal result blocks the Bootstrap Preview. GH-022 performs GET requests only and does not create target refs, commits, PRs, or settings.

## GH-005 — guarded branch/ref deletion

The registered operation is `rest.refs.delete` (capability GH-005). The published Gateway v0.1.2 contract requires these App permissions on the exact target installation:

- `Contents: write`
- `Administration: read`
- `Pull requests: read`
- `Issues: read`
- `Actions: read`

Issues:read is used to verify linked Issue work; Actions:read inventories active workflow runs. Both are mandatory fail-closed lifecycle checks.

Before requesting deletion, inspect the exact current default-branch SHA, branch SHA, repository visibility, branch protection, active rulesets, open PR head/base references, linked Issue work, and active workflow runs. Never request deletion of the default/protected branch, a branch matched by an active ruleset, or a branch referenced by an open PR.

The required `params` fields are:

- `ref`: `heads/<branch-name>`, not `refs/heads/<branch-name>`.
- `expected_sha`: full lowercase 40-character branch HEAD SHA.
- `expected_default_branch_sha`: full lowercase 40-character current default-branch SHA.
- `lifecycle_disposition`: `DELETE` when useful changes are already preserved; `DISCARD` only when unique content is intentionally being abandoned under the user's standing authorization.
- `lifecycle_evidence`: evidence identifying the exact reviewed branch/ref and SHA plus the reason for deletion. It must repeat the exact branch name and full SHA; use the sentence `Exact target ref heads/<branch> at expected SHA <40-character-sha>.`
- `confirm_no_linked_issue_work`: `true`, as an evidence-backed attestation after the linked-Issue scan.

When the branch's useful changes were replayed into a different merged PR, include `replacement_pr_number` and name that exact `PR #N` in `lifecycle_evidence`. Gateway verifies that the replacement PR is merged into the current default branch and that every branch-specific changed path matches the merge tree by type, mode, and blob SHA. For an open replacement PR, include its exact `replacement_pr_branch` and `replacement_pr_head_sha` as well; an open transfer is not a merge.

For unique tree content not proven preserved, `DELETE` requires the paired `archive_tag` and `expected_archive_tag_sha` proof. Explicit `lifecycle_disposition: DISCARD` instead requires `confirm_unique_content_discard: true` and returns the discarded paths. Never combine archive proof with `DISCARD`.

Request shape:

```text
gateway-request:v1
{
  "schema_version": 1,
  "request_id": "agent-YYYYMMDD-ref-delete-0001",
  "operation": "rest.refs.delete",
  "target": {
    "repository": "OWNER/REPOSITORY"
  },
  "params": {
    "ref": "heads/branch-name",
    "expected_sha": "FULL_40_CHARACTER_BRANCH_HEAD_SHA",
    "expected_default_branch_sha": "FULL_40_CHARACTER_DEFAULT_BRANCH_SHA",
    "lifecycle_disposition": "DELETE",
    "lifecycle_evidence": "Exact target ref heads/branch-name at expected SHA FULL_40_CHARACTER_BRANCH_HEAD_SHA. The useful changes are already preserved in PR #123.",
    "confirm_no_linked_issue_work": true,
    "replacement_pr_number": 123
  }
}
```

Replace every placeholder with live, verified values. Do not include `replacement_pr_number` unless the exact merged replacement PR proves preservation of the branch's useful changes. Do not invent archive evidence or claim a branch's unique changes were preserved without path/type/mode/blob-SHA comparison.

The Gateway revalidates both SHAs, checks default/protected status, active rulesets, open PR references, linked Issue work, and active workflows, then verifies ref absence. GitHub's delete-ref endpoint does not support atomic compare-and-delete; SHA checks are preconditions, not an atomic server-side guard. Never describe deletion as atomic or weaken protections to force it.

If the Gateway reports stale SHA, protected/default branch, active ruleset, open-PR reference, linked Issue work, active workflow, missing permission, uninstalled App, untrusted actor, or visibility rejection, stop and report that exact reason. Do not retry with broader permissions or bypass controls.

## GH-029 — guarded per-pull-request Auto-merge

Use the central Gateway operation `rest.pull_requests.auto_merge.enable` when an exact, reviewed PR should enter GitHub's normal Auto-merge lifecycle. This is separate from repository-level Auto-merge configuration (GH-024).

The target installation must grant both **Contents: write** and **Pull requests: write**. GitHub's App-backed `enablePullRequestAutoMerge` GraphQL mutation requires both permissions. Qualify the exact target with GH-022 before submitting the request; do not assume permissions from a different repository or from the human account.

Request parameters are deliberately narrow:

- `pull_number`: positive PR number in the exact target repository.
- `expected_head_sha`: full lowercase 40-character head SHA read from that PR immediately before submission.
- `merge_method`: one of `merge`, `squash`, or `rebase`, and already enabled in the target repository settings.

The Gateway binds the repository node ID from the target-scoped repository read and verifies `autoMergeAllowed=true` plus the selected merge-method setting. It then reads the exact PR and requires:

- the PR is open, unmerged, and not a draft;
- both head and base belong to the exact target repository (fork-head PRs are rejected);
- the current head SHA exactly equals `expected_head_sha`;
- GitHub confirms `mergeable=true` and `mergeable_state=blocked` or `unstable` because normal required reviews or checks remain outstanding. A `clean` state means the PR is already immediately mergeable and GH-029 is not applicable; use the normal protected merge path after all checks pass. Dirty, behind, unknown, or unsupported states are rejected.

The executor uses the PR node ID obtained from that exact target-bound read, the requested method, `expectedHeadOid`, and the Gateway request ID as `clientMutationId`. It independently reads back the same PR node, open state, head SHA, and exact Auto-merge method. An already-enabled identical method is idempotent success; a different existing method is rejected.

GH-029 **does not** merge the PR directly, change repository settings, change merge methods, update the PR branch, alter review state, enqueue a merge queue, or bypass required checks, reviews, or branch protections. GitHub performs the eventual merge only when the target repository's normal governance permits it. A dispatch/preview result alone is not success; verify the exact Gateway result and target PR state before reporting completion.

### GH-029 result handling

- `AUTO_MERGE_NOT_APPLICABLE`: GitHub reports the PR as already immediately mergeable (`clean`). Do not force the mutation; follow the repository's normal protected merge path after confirming all checks.
- `PULL_REQUEST_NOT_MERGEABLE`: inspect the exact head/base and resolve conflicts, stale/behind state, or unavailable mergeability before retrying with a fresh head SHA.
- `GRAPHQL_MUTATION_REJECTED`: inspect the bounded sanitized GraphQL error details and independently read back the PR. Never retry an uncertain mutation until read-back proves that Auto-merge is still unset or already enabled with the exact requested method.

Example request:

```text
gateway-request:v1
{
  "schema_version": 1,
  "request_id": "gateway-YYYYMMDD-pr-auto-merge-0001",
  "operation": "rest.pull_requests.auto_merge.enable",
  "target": {
    "repository": "OWNER/REPOSITORY"
  },
  "params": {
    "pull_number": 123,
    "expected_head_sha": "0123456789abcdef0123456789abcdef01234567",
    "merge_method": "squash"
  }
}
```

## Ownership and credential boundaries

- The operator owns the Gateway fork, GitHub App, App ID, private key, and trusted actor list.
- `GATEWAY_APP_ID` and `GATEWAY_APP_PRIVATE_KEY` exist only in the Gateway repository's Actions variable/secret configuration.
- The App must be installed on every exact target repository that needs central operations, with only the required permissions approved.
- A target repository needs no Gateway token, secret, PAT, privileged workflow, or extra package.
- GitHub Actions remains the default runner. No standalone runtime, paid provider, local clone, or workstation package installation is required for the Issue Inbox flow.
- Target branch protection, rulesets, required checks, and repository policy remain authoritative.

## Canonical references

Use the operator's configured Gateway instance and read its current files before claiming live support:

Resolve the Gateway repository and immutable source SHA only from `.github/agent-gateway.json`. Require `.github/agent-gateway-skill.json` to carry the same `source.ref` and `version`; fetch the Skill, schema, and operation registry from that exact commit. Never construct a privileged request from a floating `main` page, an unpinned example, or a stale consumer Skill.

- [Gateway agent guide](https://github.com/mojtaba-arvin/github-agent-gateway/blob/main/docs/agent/agent-guide.md)
- [ChatGPT integration notes](https://github.com/mojtaba-arvin/github-agent-gateway/blob/main/docs/integrations/chatgpt/README.md)
- [Capability catalog](https://github.com/mojtaba-arvin/github-agent-gateway/blob/main/docs/product/capabilities.md)
- [Operation registry](https://github.com/mojtaba-arvin/github-agent-gateway/blob/main/gateway/api_contract.py)
- [Fork and operator setup](https://github.com/mojtaba-arvin/github-agent-gateway/blob/main/docs/operator/fork-setup.md)

These links identify canonical upstream documentation, not a substitute for checking the configured fork's live state, visibility, permissions, and App installation.
