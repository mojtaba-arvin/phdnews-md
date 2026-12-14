# GraphQL parser implementation status

## Pinned source
- Repository: `p1458/phdnews`
- Commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Snapshot: `migration/snapshots/source/templates.json`
- Expected template documents: 13

## Committed implementation
- Parser: `tools/migration/parse_graphql_templates.py`
- Tests: `tests/test_parse_graphql_templates.py`
- Test cases: 10
- Expected output: `migration/intermediate/graphql-template-selection-ir.json` (not yet generated or committed)

The parser tokenizes comments, quoted and block strings, names, values, arguments, directives, aliases, and selection punctuation. It parses operations and fragment definitions, nested selection sets, inline fragments, variable definitions, and fragment spreads. Expansion retains response paths and source field paths separately, with source file/blob provenance, locations, fragment trace, arguments, directives, and type conditions. Duplicate definitions are compared structurally; conflicts, cycles, and unresolved spreads are reported rather than silently resolved.

## Execution status
- Parser source committed: yes.
- Unit tests committed: 10.
- Parser executed against the pinned 13-file snapshot locally: yes (user-reported command completed successfully).
- Generated IR generated locally at the expected output path: yes; `--check` verified the generated file against the committed parser.
- Unit tests executed locally: yes (`Ran 10 tests ... OK`).
- Parser check result: `verified 13 documents and 604 paths`, matching the document and unique-path totals in the existing expanded-field inventory.

## Validation evidence
The repository owner ran the generation, unit-test, and deterministic-check commands locally. The reported results were 10 passing tests and `verified 13 documents and 604 paths`. The generated IR is reproducible and present in the owner's local working tree; it is not committed as a repository artifact in this change. This validates parser execution and deterministic output checking, but does not constitute a field-by-field set comparison with the separately maintained full-corpus page-data reconciliation.


## Compiler behavior verified

The source manifest declares Gatsby `^3.14.5` and `babel-plugin-remove-graphql-queries ^4.2.0-next.0`. Gatsby 3.14.5 `query-compiler.js` uses a global fragment registry, compares duplicate definitions using GraphQL.js `print(def)`, ignores identical duplicates after first registration, reports and removes conflicting duplicate names, resolves fragment spreads recursively, reports missing fragments, and rejects multiple root queries per source file.

The two duplicate names in this repository are:
- `termSeoFields`: `cat-index.js` and `tag-index.js`, structurally identical.
- `postSeoFields`: `index.js` and `shared.js`, structurally identical.

The parser mirrors these compiler decisions with an order-preserving, location-free normalized AST comparison. It does not claim byte-for-byte equivalence with GraphQL.js `print`, and it does not replace Gatsby schema validation.
