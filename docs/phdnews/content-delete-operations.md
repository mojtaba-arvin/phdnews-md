# Safe content deletion and relationship lifecycle

This contract separates reversible logical deletion from irreversible physical deletion. It applies only to canonical records under `database/records/` and `database/relationships/`; migration and extraction trees are never delete targets.

## Versioned request

An owner-authored Issue comment begins with `content-delete:v1` and contains JSON validated by `schemas/phdnews/content-delete-request-v1.schema.json`:

```text
content-delete:v1
{
  "request_id": "delete-tag-example-01",
  "operation": "delete",
  "expected_base_sha": "<exact-main-commit-sha>",
  "type": "tag",
  "id": "tag:example",
  "delete_mode": "logical",
  "expected_record_sha256": "<exact-record-sha256>",
  "reason": "The term is obsolete and no longer needed."
}
```

Every request binds the exact `main` SHA and record SHA-256. A stale base or record digest is rejected before mutation.

## Logical deletion

`delete_mode: logical` changes only the canonical record's `status` to `archived`. The record, Markdown body, provenance, stable identity, and all relationships remain intact. This is the reversible default and requires no separate destructive approval. The existing `archive` operation remains supported for compatibility.

## Physical deletion

`delete_mode: physical` never runs from the initial request alone. The workflow records `APPROVAL_REQUIRED` and waits for a second owner-authored Issue comment beginning with `content-delete-approval:v1`:

```text
content-delete-approval:v1
{
  "request_id": "delete-tag-example-01",
  "payload_sha256": "<canonical-request-payload-sha256>",
  "expected_base_sha": "<same-exact-main-commit-sha>",
  "confirm_physical_delete": true
}
```

The approval is bound to the exact request ID, canonical payload digest, and base SHA. It cannot authorize a modified request or a different record revision.

Before a physical delete commit is created, the workflow inventories inbound dependencies across typed record fields, generic envelope references, relationship endpoints, and Markdown `phdnews://` links. Any inbound reference blocks deletion. The guarded CLI repeats the check on the feature branch immediately before unlinking the canonical record. The full database validator and test suite then run on the PR; the PR is issue-linked and eligible for auto-merge only after all required checks pass.

A successful physical deletion retains its audit trail in the owner authorization comment, request/result comments, PR, commit metadata, and merged Git history. The workflow closes the tracking Issue only after the merge commit is verified reachable from `main`.

## Relationship integrity

Generic envelope references are validated against both target identity and target type. Relationship endpoint checks remain type-specific. The physical-delete dependency scan includes every currently modeled inbound edge and fails closed if the canonical dataset cannot be indexed. Cyclic dependencies block deletion until their edges are explicitly repaired or removed through their own validated requests. A `BLOCKED_REFERENCES` result is terminal for that request ID; after dependencies are repaired, submit a new request ID against the new main SHA. An `APPROVAL_REQUIRED` result is not terminal and can be resumed by its matching approval comment.

## Verification

Run `make test` and `python3 scripts/phdnews_content.py validate`. The deletion tests cover logical retention, stale record digests, missing physical approval, typed/generic/Markdown inbound edges, and successful deletion only after a zero-reference read-back.

## Verification coverage

The logical-archive test matrix covers every configured record family in `RECORD_FOLDERS` and every typed relationship family in `RELATIONSHIP_ENDPOINTS`; it verifies that the record body remains intact and that inbound references are not rewritten. Physical-delete tests cover typed relationship endpoints, typed and generic references, reference cycles, `parent_ids`, and `phdnews://` Markdown links. The destructive path remains blocked until a separate owner-authored approval matches the exact request digest and expected base SHA.
