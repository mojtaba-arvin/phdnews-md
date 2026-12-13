# Public page-data manifest reconciliation

## Pinned inputs

- Destination manifest: `migration/inventory/public-page-data-manifest.yaml` on destination `main` at commit `676c11b89d91d33376834b2856becc67e73b747e`.
- Legacy source: GitLab project `p1458/phdnews` (project ID `32649120`).
- Exact public Build commit: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- Tree root: `gatsby-site/public/page-data`.

## Reconciliation method

Compared the committed manifest's path-to-Git-blob-SHA entries with the recursive Git tree returned by GitLab for the exact pinned Build commit. The tree comparison uses Git object IDs from the source repository; it does not download, normalize, or rewrite file payload bytes.

## Results

| Check | Expected | Observed | Result |
|---|---:|---:|---|
| Manifest file entries | 432 | 432 | pass |
| Source tree blob entries | 432 | 432 | pass |
| Exact path matches | 432 | 432 | pass |
| Exact Git blob SHA matches | 432 | 432 | pass |
| Missing manifest paths | 0 | 0 | pass |
| Unexpected source paths | 0 | 0 | pass |
| Blob SHA mismatches | 0 | 0 | pass |
| Recursive tree entries including directories | — | 883 | observed |

The complete comparison produced no missing, unexpected, or mismatched entries.

## What this proves

- The committed 432-entry manifest exactly identifies the 432 file blobs present below the pinned public Build `page-data` root.
- The previous manifest reconciliation gap is closed at the Git object/path inventory level.
- This is stronger than comparing only file counts: each path is matched to its exact source Git blob SHA.

## What this does not prove

- The local Python extractor was not executed against all 432 payload files in a protected workspace.
- No full payload values, entity records, or Markdown content were extracted or migrated in this step.
- JSON parsing and structural scanning results remain the previously recorded 432-file scan; this tree comparison does not rerun them.
- GraphQL nested field-path expansion, complete fragment closure, WordPress schema/rows, runtime behavior, and corpus-wide relationship integrity remain separate work.

## Reproduction

1. Read the manifest entries from `migration/inventory/public-page-data-manifest.yaml`.
2. Enumerate the recursive tree at GitLab project `32649120`, ref `31e75b2f20d89b7b19db34a005246ea83cd8fae3`, path `gatsby-site/public/page-data`.
3. Keep blob entries only.
4. Compare the exact relative path and Git blob SHA maps.
5. Require equal cardinality and zero missing, unexpected, or mismatched entries.

No payload values were committed.