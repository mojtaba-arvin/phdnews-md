# Content request auto-merge lifecycle

The issue-linked content writer must not stop at an open PR after validation. The PR is an auditable intermediate artifact; successful completion means the exact validated PR head was merged into `main`, the merge SHA was read back, a terminal result was posted to the source Issue, and only then was the Issue closed.

## State model

| State | Meaning | Retry/closure |
|---|---|---|
| `PR_OPENED` | PR exists; not a terminal success | Non-terminal. Resume the matching PR. |
| `MERGE_PENDING` | GitHub auto-merge was enabled but required checks or merge-queue processing remain pending | Non-terminal. Keep the Issue open and resume idempotently. |
| `MERGED` | GitHub reports the PR merged and a merge commit SHA was read back | Terminal. Post the result, then close the Issue as completed. |
| `STALE_BASE`, `REJECTED`, `CONFLICT` | The request cannot safely proceed without a new request or corrected input | Terminal failure; do not close as completed. |
| `ERROR`, `VALIDATION_FAILED` | Transient or validation failure | Retryable; retain the Issue and evidence. |

## Merge authority and safety

Automatic merge covers create, update, repair, and logical archive requests. Logical archive is a guarded update that sets the canonical envelope status to `archived`, preserving the record and all references. Physical deletion and inbound-reference removal remain separately gated by Issue #326 and are never part of this writer.

- The writer uses GitHub's native `gh pr merge --auto --squash` flow after canonical database and repository policy validation.
- GitHub branch protection, required status checks, and any merge queue remain authoritative. The writer never uses `--admin`, force-push, or a protection bypass.
- The PR head must still equal the exact SHA returned by the final validation run before auto-merge is requested. A changed head is a validation failure, not a success.
- The writer waits for the merged state and requires a non-empty merge commit SHA. A timeout produces `MERGE_PENDING`; it does not claim that the change merged.
- The source Issue is closed only after the `MERGED` result comment is successfully posted. Closure uses the completed reason.
- If the result was posted but Issue closure failed, a later idempotent retry recognizes `MERGED` and retries closure without repeating the content write.
- Source branch deletion is not performed by this workflow. Branch lifecycle cleanup remains a separate exact-SHA Gateway GH-005 operation.

## Idempotency

`PR_OPENED` and `MERGE_PENDING` are deliberately non-terminal. A repeated matching `content-write:v1` request resumes the same branch/PR and rechecks the merge state. A `MERGED` result is terminal. Reusing a request ID with a different payload remains a conflict.

## Validation

Unit tests cover terminal and retryable states, auto-merge command safety, pending behavior, and completed-reason Issue closure. The canonical database and repository policy workflows are still required for every request PR.

## Generated-output commits

The canonical database workflow may commit deterministic database and reconciliation reports back to the PR branch. That commit changes the PR head and invalidates checks attached to the earlier SHA. The writer must observe the new head, rerun the required policy, canonical-database, and release validations against that exact SHA, and request native auto-merge only after all required checks are green for the final head. A successful run on a pre-generation SHA is not merge evidence.
