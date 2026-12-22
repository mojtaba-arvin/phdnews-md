# Content request Issue form contract

The repository-owned form at `.github/ISSUE_TEMPLATE/content_request.yml` is the human-facing entry point for routine content requests.

## Supported operations

The form exposes only:

- `Create`
- `Update`
- `Repair`
- `Archive (logical deletion)` (sets the canonical record status to `archived` and preserves the record and inbound references)

Physical deletion is deliberately absent. It requires the separately defined high-risk authorization and complete inbound-reference checks owned by Issue #326.

## Human-facing fields

The form asks for readable content information rather than internal record IDs or repository implementation details:

- Operation and content family
- Human-readable title/name, locale, summary, and complete Markdown body
- Author, taxonomy, related content, media/captions/alt text/provenance
- External sources and SEO metadata
- Publication intent, existing public URL/title when applicable, and validation notes

The Markdown field is configured with GitHub's `render: markdown` behavior so the Issue body is a readable preview rather than a raw schema dump. Unknown internal IDs, paths, and URLs must not be guessed.

## Machine request boundary

The existing `content-write:v1` owner-authored Issue-comment JSON contract remains the execution boundary. The form does not grant write authority and does not permit the Issue body to select a repository, ref, branch, or destination path.

For each request, the owner-authored machine payload is the canonical request object. Before any branch is created, the workflow renders a human-readable preview from that exact payload, resolves internal references to readable names, appends or replaces one generated preview block in the Issue body, reads the Issue back from GitHub, and verifies that the preview block carries the exact payload SHA-256 and expected rendered content. The payload is validated against the versioned content-write request schema; the guarded canonical CLI and issue-linked workflow remain authoritative for writes.

The generated preview includes the operation, record family, human-readable target, changed record fields, resolved author/taxonomy/media/relationship references, SEO fields, reason, and a digest/length for the full Markdown body (the complete body remains visible in the submitted form above). Missing references fail with plain-language guidance and the request is not written. Internal IDs, expected base SHAs, and record hashes are never shown in the preview.

The preview is generated automatically after an owner-authorized content-write:v1 comment; submitters do not need to construct it or provide internal IDs. Do not edit the generated block by hand. To change the request, update the source form and submit a new request payload. The deterministic renderer is available through scripts/phdnews_content_request_preview.py, and its output is verified by tests/test_phdnews_content_request_preview.py.

## Validation

`tests/test_content_request_issue_form.py` validates the YAML structure, operation allowlist, required fields, human-readable reference policy, Markdown rendering declaration, and explicit exclusion of physical deletion. The repository policy workflow parses the form as part of the canonical template checks.


This change guarantees exact payload-to-preview parity. Field-by-field reconciliation between every raw Issue form field and the machine payload, plus explicit per-link/per-media validation rows, remains tracked in Issue #327. Do not mark the parent Issue complete until those checks are implemented and tested.
