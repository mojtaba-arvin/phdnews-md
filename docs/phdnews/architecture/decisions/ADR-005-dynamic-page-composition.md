# ADR-005: Declarative dynamic page composition

- **Status:** Proposed
- **Date:** 2026-12-12

## Context

The legacy Gatsby/React project uses page templates, reusable components, widgets, navigation and ad components, and data-dependent rendering. The target must preserve the ability to define different page layouts without hardcoding every route.

## Decision

Represent each page as a route/data-binding definition that selects a versioned layout/template and composes named regions with ordered component instances. Component definitions declare props, slots, renderer key, accessibility, responsive behavior, and supported versions. Widgets and editorial blocks remain separate concepts.

## Alternatives considered

- **One fixed global layout:** rejected because it cannot express arbitrary page-specific composition.
- **Copy full component trees into every page:** rejected because it duplicates shared configuration and makes updates inconsistent.
- **Store renderer code in Markdown:** rejected because data must remain declarative and safely validated.

## Consequences

- A component registry and compatibility validator are required.
- Bindings and visibility predicates must be constrained and versioned, not arbitrary code.
- A page is renderable only when its required component contracts are supported by the selected renderer.
- The legacy behavior inventory must precede finalization of component schemas.

## Open validation

Inventory every legacy template/component and its props, defaults, data dependencies, conditions, responsive behavior, events, and error/empty states. Confirm whether the legacy system actually supports all proposed rule dimensions before migrating them as facts.
