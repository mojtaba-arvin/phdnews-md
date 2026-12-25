# Media asset locators and rights

Media records distinguish three concepts:

- `source_url` is the public HTTP(S) URL used to display an already-hosted rendition. PhDNews legacy media commonly points to `https://phdnews.github.io/m/i/...`.
- `asset_path` (including variant paths) is a migration-local build locator into the temporary copy under `migration/assets/legacy/phdnews-m/`. It is not a public URL and must not be used as a canonical delivery address. It remains temporarily available to deterministic local-byte validation and migration tooling; new consumers should prefer `source_url`.
- `legacy.exact_source_paths` contains repository-relative paths as they existed in the historical `source_repository` at `source_commit`. Together, those fields identify immutable Git objects. They are intentionally paths, not URLs.

## Rights and display

`rights.permission_status: unknown` means the right to copy or redistribute the bytes has not been established. It must not be silently promoted to `verified` because a repository or URL is public.

Displaying an existing externally hosted image by its validated `source_url` is distinct from copying or rehosting its bytes. The preview may therefore load a validated HTTP(S) source URL when local copying is disallowed or unavailable. Local copying into preview output remains restricted to `verified` and `not_applicable`. Remote images are not downloaded, cached, or included in generated-site output by this fallback. The preview rejects remote media URLs without a host or with embedded username/password credentials before emitting the image reference.

## Markdown rendering

Article bodies whose top-level `body_format` is `markdown` are parsed by MarkdownIt. For example, `**bold**` renders as `<strong>bold</strong>`. Only records explicitly marked `body_format: legacy_html` are displayed as escaped source; historical `extensions.migration.source_body_format` records the input format and does not override the canonical output format.
