# ADR-004: Markdown records with YAML frontmatter and typed blocks

- **Status:** Proposed
- **Date:** 2026-12-12

## Context

Editorial prose and structured presentation data must coexist without making Markdown an untyped blob or requiring one sidecar JSON file for every small structure.

## Decision

Use one Markdown file per logical entity. Put identity, lifecycle, compact metadata, references, and provenance in YAML frontmatter. Put long-form prose and ordered rich content in the body using a versioned typed-block/directive grammar. Store binary assets separately.

## Alternatives considered

- **One JSON file per entity:** strong machine structure but poor editorial authoring for long prose.
- **Unstructured Markdown with conventions in prose:** rejected because references and component props cannot be validated reliably.
- **Arbitrary embedded HTML/JSX:** rejected as canonical storage because it is renderer-specific and creates executable-content/security ambiguity.

## Consequences

- The directive grammar, escaping, nesting, and parser behavior must be formally specified.
- Frontmatter size must remain bounded and compact.
- Schemas and conformance fixtures must be versioned independently from renderer component versions.

## Open validation

Implement a parser prototype and evaluate nested regions, ordered blocks, multiline props, safe escaping, malformed directives, YAML edge cases, diff readability, and round-trip determinism. Until that work passes, the example syntax remains illustrative rather than a frozen standard.
