# ADR-002: Separate domain, presentation, design, and delivery models

- **Status:** Accepted target direction
- **Date:** 2026-12-12

## Context

The legacy application mixes database-backed content with Gatsby/React templates, hardcoded navigation/footer values, widgets, ad implementations, styles, and static assets. Migrating only relational rows would lose part of the website's observable behavior.

## Decision

Maintain distinct but reference-linked models for editorial content, taxonomy, presentation composition, navigation, advertising, design system, site settings, relationships, migration evidence, and generated delivery projections. Renderer implementation remains code; its supported configuration is a versioned data contract.

## Alternatives considered

- **Content-only Markdown database:** rejected because it cannot describe dynamic page composition or hardcoded presentation data.
- **Store the old source code verbatim as the database:** rejected because code is not a portable, validated content model and binds data to one implementation.
- **One universal entity type:** rejected because it obscures domain constraints and weakens validation.

## Consequences

- Component definitions, layouts, regions, menu items, ad placements, and design tokens need schemas and registries.
- A renderer compatibility matrix is required.
- The migration must inventory source code and built output as well as database records.
- Model boundaries add files but prevent unrelated concerns from becoming entangled.

## Validation

Reconcile every legacy route, template, component, menu, icon, ad implementation, and design asset to a target record/contract or explicit exception.
