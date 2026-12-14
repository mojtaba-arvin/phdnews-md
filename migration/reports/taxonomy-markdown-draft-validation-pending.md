# Taxonomy Markdown validation gate — pending

**Status:** NOT EXECUTED. No pass/fail result is asserted.

## Scope

- 60 provisional taxonomy Markdown drafts from Batch 001–006.
- Markdown envelope and YAML 1.2 subset parser.
- Typed directive parser and block schema.
- Taxonomy Draft 2020-12 schema.
- Stable-ID uniqueness and internal reference resolution.
- URI locator uniqueness (URI locators are not identity).

## Current evidence

- Parser/resolver conformance suite: 15 test methods are present in `tests/test_taxonomy_markdown_drafts.py`.
- Test execution: not performed in this connector-only session; no repository checkout/runtime is available here.
- Corpus validation: not performed.
- GitHub Actions: intentionally disabled by repository owner; no workflow was enabled or modified.
- Canonical records promoted: 0.
- Batch 007: not started; next source row remains 61.

## Required local execution

From a clean checkout of `main`:

```sh
python3 -m pip install -r requirements-test.txt
python3 -m unittest discover -s tests -v
make taxonomy-validate
```

The corpus command writes `migration/reports/taxonomy-markdown-draft-validation.json`.

## Pass criteria

Do not mark this gate complete unless:

1. The full unittest suite exits successfully.
2. Exactly 60 documents are discovered.
3. All 60 documents parse and pass the taxonomy schema.
4. There are no duplicate stable IDs or URI locators.
5. There are no unresolved or wrong-type internal references.
6. The JSON report records `success: true`.

If any criterion fails, preserve the failure evidence, correct the parser/schema/data mapping, and rerun. Do not generate Batch 007 or promote provisional records until the gate passes.
