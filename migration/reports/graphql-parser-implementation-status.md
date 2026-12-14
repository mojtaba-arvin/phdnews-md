# GraphQL parser implementation status

## Pinned source
- Repository: `p1458/phdnews`
- Commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Snapshot: `migration/snapshots/source/templates.json`
- Expected template documents: 13

## Committed implementation
- Parser: `tools/migration/parse_graphql_templates.py`
- Tests: `tests/test_parse_graphql_templates.py`
- Test cases: 7
- Output: `migration/intermediate/graphql-template-selection-ir.json`

The parser tokenizes comments, quoted and block strings, names, values, arguments, directives, aliases, and selection punctuation. It parses operations and fragment definitions, nested selection sets, inline fragments, variable definitions, and fragment spreads. Expansion retains response paths and source field paths separately, with source file/blob provenance, locations, fragment trace, arguments, directives, and type conditions. Duplicate definitions are compared structurally; conflicts, cycles, and unresolved spreads are reported rather than silently resolved.

## Execution status
- Parser source committed: yes.
- Unit tests committed: 7.
- Parser executed against the pinned 13-file snapshot in this environment: no.
- Unit tests executed in this environment: no.
- Existing expanded-field report: prior generated evidence (13 documents, 13 operations, 4 fragment names, 6 definition sites, 2 identical duplicates, 0 conflicts, 0 unresolved spreads, 604 unique response paths). It is not yet asserted to be reproduced by the committed parser.

## Required completion
1. Run `python tools/migration/parse_graphql_templates.py`.
2. Run `python -m unittest tests.test_parse_graphql_templates`.
3. Run `python tools/migration/parse_graphql_templates.py --check`.
4. Compare the generated IR against the existing 604-path report and reconcile any differences.
5. Keep #11 open until all three commands pass and the regenerated output is committed or deterministically checked.
