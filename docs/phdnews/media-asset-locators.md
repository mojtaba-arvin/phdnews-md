# Media asset contract v2, build inputs, and rights

Canonical media records use `schema_version: 2` and separate public metadata from migration-local filesystem details.

## Canonical fields

- `source_url` is an optional public HTTP(S) URL used directly by consumers as an image `src`; consumers do not download, copy, cache, or re-host image bytes. It is included only when a genuine public URL is known; it is never synthesized from a repository-relative path.
- Each `variants[]` entry may carry its own `source_url` for that exact rendition. The record-level `source_url` identifies the primary rendition only; consumers must not assume it also identifies every alternate variant. A variant without a public URL is unavailable to URL-only consumers and must not be reconstructed from `git_blob_sha1`.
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

Consumers use the validated `source_url` (or the selected variant's `source_url`) directly in rendered markup. They are not expected to fetch the bytes at build time or serve a local copy. The browser requests the image from its existing host. The database build validates URL syntax and safety but does not promise that a remote host will remain available. No URL is synthesized from a Git blob hash or migration-only path. Any optional mirroring/re-hosting is a separate capability and remains restricted to `verified` and `not_applicable` rights. URLs without a host or with embedded username/password credentials are rejected before an image reference is emitted.

## Consumer resolution

1. Resolve the media record by its typed `media_asset:<id>` reference.
2. If the consumer selects a rendition, use that variant's `source_url` when present.
3. For the primary rendition only, fall back to the record-level `source_url` when no variant URL is supplied.
4. Emit the selected URL directly as `img src` (and optionally build responsive `srcset` entries from other variants that have their own URLs).
5. If no applicable public URL exists, treat that rendition as unavailable; do not derive a URL from `git_blob_sha1`, `sha256`, `asset_path`, or the migration manifest.

Consumers must not download or re-serve image bytes as part of the normal database build.

## Markdown rendering

Article bodies whose top-level `body_format` is `markdown` are parsed by MarkdownIt. For example, `**bold**` renders as `<strong>bold</strong>`. Only records explicitly marked `body_format: legacy_html` are displayed as escaped source; historical `extensions.migration.source_body_format` records the input format and does not override the canonical output format.
