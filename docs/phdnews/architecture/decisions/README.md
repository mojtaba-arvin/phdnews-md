# Architecture decision register

This register is authoritative for the target PhDNews Markdown database. ADRs describe intentional decisions and their status; implementation evidence is tracked separately.

| ID | Decision | Status |
|---|---|---|
| ADR-001 | Git/Markdown is canonical; databases and indexes are projections | Accepted target direction |
| ADR-002 | Separate content, presentation, design, navigation, advertising, and delivery models | Accepted target direction |
| ADR-003 | Stable IDs and explicit typed relationships | Accepted target direction |
| ADR-004 | Markdown + YAML frontmatter + typed blocks | Proposed pending parser contract |
| ADR-005 | Dynamic page composition via versioned component contracts | Proposed pending source inventory |
| ADR-006 | Source-aware, loss-aware, idempotent migration | Accepted migration policy |
| ADR-007 | Generated read models for performance; SQLite is optional | Accepted target direction |
| ADR-009 | Minimal static database preview on GitHub Pages | Accepted |

## ADR lifecycle

An ADR contains: status, date, context, decision, alternatives considered, consequences, validation/evidence, and supersession link. Use **Proposed** for choices needing implementation or source validation, **Accepted** for a committed direction, **Rejected** for a considered alternative, and **Superseded** when replaced. Do not rewrite historical rationale; add a new ADR when a decision changes.
