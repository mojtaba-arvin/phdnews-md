# Page-data extraction runbook

## Pinned input

Use the GitLab source commit recorded in `migration/inventory/accessible-source-inventory.yaml`:

`31e75b2f20d89b7b19db34a005246ea83cd8fae3`

The expected input directory is `gatsby-site/public/page-data`. The path-level manifest is `migration/inventory/public-page-data-manifest.yaml`; it enumerates all 432 JSON blobs and their Git object IDs.

## Prepare a local source snapshot

Fetch the legacy repository at the exact pinned commit in a controlled workspace. Do not copy production credentials or unrestricted database exports into the repository.

## Run

```sh
python3 tools/migration/extract_page_data.py \
  --source-root /path/to/phdnews/gatsby-site/public/page-data \
  --output-dir /path/to/protected-migration-output \
  --source-commit 31e75b2f20d89b7b19db34a005246ea83cd8fae3 \\
  --manifest /path/to/phdnews-md/migration/inventory/public-page-data-manifest.yaml
```

The extractor sorts input paths, parses each JSON object, records the Git blob SHA-1 and SHA-256 of the exact source bytes, preserves the parsed `result.data` payload in a JSONL IR, and reconciles every relative source path and Git blob SHA against the pinned manifest. It accepts paths relative to `gatsby-site/public/page-data` and classifies route families from those root-relative paths. The report excludes machine-specific absolute paths so identical source bytes and arguments produce identical outputs. Writes are atomic. Exit code 0 means every discovered JSON file parsed and manifest reconciliation is clean; exit code 2 means parse errors or missing, unexpected, or hash-mismatched files require investigation.

## Security and handling

The IR may contain user-generated comments or other personal data. Keep generated JSONL and reports in an access-controlled workspace. Do not commit generated payloads to Git. Only sanitized counts, schema findings, hashes, and exception summaries may be committed.

## Reconciliation gates

- Discovered file count must equal 432 for this pinned build.
- Every path and Git blob SHA must match `public-page-data-manifest.yaml`.
- Every file must be valid JSON or have a recorded exception.
- Every route and component chunk must be represented in the report.
- No record is considered migrated until field mapping, relationship reconciliation, and reverse validation pass.
