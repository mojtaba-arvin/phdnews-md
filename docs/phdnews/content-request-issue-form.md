# Content request Issue form contract

The repository-owned form at .github/ISSUE_TEMPLATE/content_request.yml is the human-facing entry point for routine content requests.

## Supported operations

The form exposes only:

- Create
- Update
- Repair
- Archive (logical deletion), which sets the canonical record status to archived and preserves the record and inbound references.

Physical deletion is deliberately absent. It requires the separately defined high-risk authorization and complete inbound-reference checks owned by Issue #326.

## Human-facing fields

The form asks for readable content information rather than internal record IDs or repository implementation details:

- Content operation and content type
- Human-readable title/name, locale, request summary, and complete Markdown body
- Author, taxonomy, related content, media/captions/alt text/provenance
- External sources and SEO metadata
- Publication intent, existing record reference, and validation notes

The Markdown field uses GitHub's render: markdown behavior so the Issue body is a readable preview rather than a raw schema dump. Unknown internal IDs, paths, and URLs must not be guessed.

## Machine request boundary

The owner-authored content-write:v1 Issue-comment JSON contract remains the execution boundary. The form does not grant write authority and does not permit the Issue body to select a repository, ref, branch, or destination path.

For each request, the owner-authored machine payload is the canonical request object. Before any branch is created, the workflow reconciles every submitted form field against that payload and the resolved canonical records. It then renders a human-readable preview from the same payload, resolves internal references to readable names, appends or replaces one generated preview block in the Issue body, reads the Issue back from GitHub, and verifies that the preview block carries the exact payload SHA-256 and expected rendered content. The payload is validated against the versioned content-write request schema; the guarded canonical CLI and issue-linked workflow remain authoritative for writes.

The generated preview includes the operation, record family, human-readable target, request summary, publication intent, existing-record reference where applicable, changed record fields, resolved author/taxonomy/media/relationship/source references, SEO fields, validation notes, and a digest/length for the full Markdown body. It also includes a per-link/per-media validation table. Missing or unsafe references fail with field-specific guidance before a branch is created. Internal IDs, expected base SHAs, and record hashes are never shown in the preview.

The preview is generated automatically after an owner-authorized content-write:v1 comment; submitters do not need to construct it or provide internal IDs. Do not edit the generated block by hand. To change the request, update the source form and submit a new request payload. A changed payload requires a new request_id and the current expected_base_sha; retry the same request_id only when the payload SHA-256 is unchanged.

## Form-to-payload reconciliation

The machine request carries human-only request metadata separately from canonical record fields:

- request_summary matches Summary and intended outcome.
- publication_intent is one of draft, ready_for_publication, update_existing_publication, or archive.
- existing_reference matches the current title, slug, route, or public URL for update/repair/archive requests; it is empty for create.
- reason matches Special validation or acceptance notes.
- Operation, entity, title, locale, Markdown body, author, taxonomy, related content, media, sources, and SEO values are compared to the corresponding canonical request data and resolved records.

Use one value per line for authors, taxonomy, related content, media, and sources. The SEO metadata field uses key/value lines: title, description, canonical_url, open_graph.title, open_graph.description, open_graph.image, twitter.title, twitter.description, and twitter.image. The request's publication intent and existing reference are workflow metadata and are not written into canonical records.

For an update that does not change the Markdown body, leave Complete Markdown content empty and omit body from the machine payload; the existing body is still link/media-validated. If the body changes, submit the complete replacement body in both places.

To keep parsing unambiguous, do not use an H3 heading that exactly matches one of the Issue Form field headings inside the Markdown article body; use H2/H4 or different wording instead.

## Link and media validation

Before branch creation, the workflow validates Markdown links, typed internal references, media IDs, media record types, local asset paths, declared byte sizes and digests, media variants, media rights status, source locators, provenance URLs, and SEO URLs. Local asset paths must resolve inside the repository and point to readable files; declared SHA-256 and Git blob SHA-1 values are checked. Internal references must resolve to canonical records. Images in Markdown must use a typed media reference such as phdnews://media/<id>; external image URLs are rejected. External http(s) links are syntax-checked but are not fetched, so the preview does not claim that a remote page or asset is reachable. External-only media records are warnings; unknown media rights are warnings; restricted/prohibited rights block the request.

## Validation

tests/test_content_request_issue_form.py validates the YAML structure, operation allowlist, required fields, human-readable reference policy, Markdown rendering declaration, and explicit exclusion of physical deletion. tests/test_phdnews_content_request_validation.py covers form/payload parity, actionable field errors, typed links, unsafe URLs, missing media, rights status, and preview validation rows. The repository policy workflow parses the form as part of the canonical template checks.

The form-to-payload reconciliation and link/media checks are deterministic pre-write gates. They do not prove external URL reachability, image visual quality, licensing beyond the canonical rights status, or final production rendering.


### Reference matching precision

Human-readable reference fields are checked against the canonical record's complete display labels and explicitly declared aliases (for example, a canonical slug). Arbitrary fragments of a name are not accepted as a reference. Use the complete title/name, exact canonical slug, public URL, or filename shown by the repository preview; do not rely on partial-name matching. This prevents a short fragment from accidentally matching a different canonical record.
