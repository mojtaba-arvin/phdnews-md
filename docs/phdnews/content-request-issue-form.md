# Content request Issue form contract

The repository-owned form at `.github/ISSUE_TEMPLATE/content_request.yml` is the human-facing entry point for routine content requests.

## Supported operations

The form exposes only:

- `Create`
- `Update`
- `Repair`
- `Archive (logical deletion)`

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

For each request, the structured payload must be derived from the same editorial request object as the human-readable Issue preview. The payload must be validated against `schemas/phdnews/content-write-request-v1.schema.json`; the guarded canonical CLI and issue-linked workflow remain authoritative for writes.

**Current limitation:** the form and strict comment transport are present, but automatic generation/parity enforcement between the complete form body and the machine payload, workflow-owned status labels, and terminal merge reporting are not yet implemented. Do not treat form submission alone as a canonical database write. The remaining work is tracked in Issues #327 and #330.

## Validation

`tests/test_content_request_issue_form.py` validates the YAML structure, operation allowlist, required fields, human-readable reference policy, Markdown rendering declaration, and explicit exclusion of physical deletion. The repository policy workflow parses the form as part of the canonical template checks.
