# Media asset contract v2, build inputs, and rights

Canonical media records use `schema_version: 2` and separate public metadata from migration-local filesystem details.

## Canonical fields

- `source_url` is an optional public HTTP(S) URL used to display an already-hosted rendition. It is included only when a genuine URL is known; it is never synthesized from a repository-relative path.
- `provenance.source_repository` and `provenance.source_commit` preserve the immutable source identity at repository/commit level.
- Rights, MIME type, dimensions, byte size, checksums, captions, alt text, and rendition metadata remain canonical record fields.
- Canonical media records do not contain `asset_path`, `variants[].asset_path`, `legacy.exact_source_paths`, `legacy`, or `provenance.source_path`.

## Migration-only manifest

Local build inputs and exact historical source paths are stored in `migration/manifests/media-asset-build-inputs.json`, keyed by media asset ID. Each entry preserves:

- the primary local build path and variant paths;
- the source repository and exact source commit;
- the original provenance source path;
- the full legacy provenance object, including `exact_source_paths`, missing-variant evidence, and source identity notes.

The manifest is a noncanonical migration/build input. It is not exported in canonical snapshots, served to site visitors, or used as a public delivery address. Preview and content-request validation resolve local bytes through this manifest and verify repository-root containment, byte size, SHA-256, and Git blob identity. Canonical consumers must not read local paths from media records.

## Rights and display

`rights.permission_status: unknown` means the right to copy or redistribute the bytes has not been established. It must not be silently promoted to `verified` because a repository or URL is public.

Displaying an existing externally hosted image through a validated `source_url` is distinct from copying or rehosting its bytes. The preview may therefore emit the validated remote URL when local copying is disallowed or unavailable. Remote image bytes are not downloaded, cached, or bundled in generated-site output; the HTML retains only the validated source URL. Local copying remains restricted to `verified` and `not_applicable`. URLs without a host or with embedded username/password credentials are rejected before an image reference is emitted.

## Markdown rendering

Article bodies whose top-level `body_format` is `markdown` are parsed by MarkdownIt. For example, `**bold**` renders as `<strong>bold</strong>`. Only records explicitly marked `body_format: legacy_html` are displayed as escaped source; historical `extensions.migration.source_body_format` records the input format and does not override the canonical output format.
