# Taxonomy Markdown validation gate — pending

**Status:** NOT EXECUTED for the complete 268-document corpus. No full-corpus pass/fail result is asserted.

## Scope

- All 268 provisional taxonomy Markdown drafts from Batch 001–027 (255 tags and 13 categories).
- Markdown envelope and YAML 1.2 subset parser.
- Typed directive parser and block schema.
- Taxonomy Draft 2020-12 schema.
- Stable-ID uniqueness and internal reference resolution.
- URI locator uniqueness (URI locators are not identity).

## Current evidence

- The prior committed JSON report validates only 100 documents and is not evidence for the complete corpus.
- Drafts from source rows 241–268 have been normalized to the established schema/provenance contract.
- Provenance timestamps for rows 61–268 have been normalized to RFC 3339 date-time values while preserving the original recorded calendar date.
- Parser/resolver conformance tests are present in `tests/test_taxonomy_markdown_drafts.py`.
- Test execution and full-corpus validation must be run in the repository checkout; no successful 268-document run is claimed here.
- GitHub Actions remain intentionally disabled by repository owner; do not enable or modify workflows.
- Canonical records promoted: 0.

## Required local execution

From the latest `main` checkout:

```sh
git switch main && git pull --ff-only origin main
python3 -m pip install -r requirements-test.txt
make test
make taxonomy-validate TAXONOMY_VALIDATION_REPORT=/tmp/taxonomy-markdown-draft-validation.json
```

The corpus command writes `/tmp/taxonomy-markdown-draft-validation.json` and expects exactly 268 documents. The temporary output path avoids overwriting an existing local validation report.

## Pass criteria

Do not mark this gate complete unless:

1. The full unittest suite exits successfully.
2. Exactly 268 documents are discovered.
3. All 268 documents parse and pass the taxonomy schema.
4. There are no duplicate stable IDs or URI locators.
5. There are no unresolved or wrong-type internal references.
6. The JSON report records `success: true` and `count_matches_expected: true`.

If any criterion fails, preserve the failure evidence, correct the parser/schema/data mapping, and rerun. Do not promote provisional records until the gate passes.
