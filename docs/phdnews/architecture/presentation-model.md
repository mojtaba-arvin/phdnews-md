# Presentation, navigation, advertising, and design model

**Status:** Proposed target architecture. The legacy project contains React/Gatsby presentation code; exact runtime behavior must be evidenced before migration is called complete.

## 1. Principle

Content records describe what is published. Presentation records describe how a route composes content and interface elements. Design records describe the visual language. Renderer code implements the contracts. Keep these concerns separate so a new renderer can reconstruct the site without embedding the old React implementation in data.

## 2. Dynamic page composition

A page is a composition of a PageDefinition, Layout, Regions, and ordered ComponentInstances.

### PageDefinition

Recommended attributes: `id`, `route`, `route_pattern`, `locale`, `status`, `layout_id`, `template_id`, `data_binding`, `seo`, `visibility`, `cache_policy`, and source provenance. A route may be exact or parameterized; route precedence and conflict behavior must be deterministic.

### Layout and Region

A Layout defines named regions/slots, their order, responsive behavior, and permitted component categories. A Region is a named composition area such as header, primary navigation, main, sidebar, content-top, content-bottom, or footer. Do not assume every page uses the same regions.

### ComponentDefinition and ComponentInstance

The definition is a versioned renderer contract; an instance is a configured use of it.

Definition fields: stable ID, version, renderer key, category, description, props schema, slots schema, default values, supported child types, responsive capabilities, style capabilities, accessibility requirements, data requirements, and deprecation state.

Instance fields: instance ID, component definition ID and version, region/parent, position, props, style overrides, data binding, visibility rules, locale, and provenance.

Component props are declarative data. They must be validated against the definition schema. Unknown props fail validation unless a versioned extension namespace explicitly permits them. Do not store JavaScript source, eval expressions, or arbitrary executable templates in Markdown.

### Widgets and blocks

Widgets are reusable data-backed compositions with explicit input contracts, refresh/cache policy, empty/error states, and item limits. Blocks are typed content primitives (image, quote, table, embed, FAQ, subscription, related content, etc.) embedded in editorial bodies. A widget is not merely an article block; their lifecycle and data dependencies differ.

## 3. Data binding and visibility

Use a constrained, declarative binding vocabulary: entity ID, typed relation traversal, route parameter, locale, site setting, and approved query identifier. Do not permit arbitrary code or unbounded query expressions.

Visibility rules should use a small versioned predicate model: audience/role (only if legacy evidence supports it), device/breakpoint, date window, locale, content status, and feature/config flags. Define missing-value behavior explicitly. Unknown predicates or unsupported versions fail closed for privileged or monetized content.

Responsive rules describe layout and component visibility by named breakpoint, not device user-agent strings. Preserve observed legacy conditions and distinguish them from target additions.

## 4. Navigation and icon registry

A Menu has stable ID, location/placement, locale, and ordered MenuItems. Each item supports label, destination, optional parent, position, icon reference, active-state matching, tooltip/accessibility label, badge, style variant, visibility rule, responsive label/visibility, and external-link policy.

Destinations are typed: internal entity/route reference or external URL. Validate internal targets and allowed external URL schemes. Nested menus must be acyclic; item ordering must be deterministic.

Icons are first-class records. Preserve source library, glyph/name, format, renderer key, accessibility semantics, and legacy CSS class mapping. For example, a legacy class such as `i-rb` is a mapping alias, not the canonical identity. Keep a distinct IconMap when one legacy token maps to multiple rendering contexts or versions. Do not assume FontAwesome or any single icon library is the future runtime dependency.

## 5. Advertising model

Separate three concerns:

- **Creative:** the actual ad payload (image, text, native card, CTA, destination, tracking metadata, variants).
- **Placement:** where and how a creative can render (page/region/slot, dimensions/format, responsive rules, count, rotation, fallback).
- **Campaign:** advertiser, start/end schedule, targeting, priority, frequency constraints, status, and optional reporting references.

Targeting is a declarative, versioned rule set, not executable scripts. Preserve every distinct legacy ad implementation and its rendering/selection behavior as a component/creative/placement contract. The source audit identified at least 14 ad component implementations; do not assume they are 14 interchangeable creative records. Map each implementation individually before normalizing.

Ad click/impression metrics are event/analytics data and are not editorial configuration. Store them only if the migration scope explicitly includes historical events and the source provides them. Never invent delivery statistics.

## 6. Design system

Model tokens by semantic name and typed value: color, typography, font family/weight/size/line-height, spacing, dimensions, border, radius, shadow, opacity, z-index, breakpoint, motion, and layout constraints. Themes bind token sets and state variants. Components may reference tokens and use narrowly scoped overrides.

Preserve raw legacy CSS/SCSS and asset references as migration evidence. Generated CSS-module class names are not canonical tokens. Extract actual computed values and semantic intent where possible, and retain legacy class-to-token/component mappings for traceability.

Assets include logos, backgrounds, fonts, sprites, icon fonts, and other visual resources with checksums, license/rights, source path, and usage references. Breakpoints and responsive rules must come from source evidence, not assumptions based on common device sizes.

## 7. SEO and route presentation

SEO metadata can be entity-level defaults with page-level overrides. Preserve canonical URL, robots, title/description, Open Graph, Twitter card, structured data, breadcrumbs, sitemap inclusion, alternate locales, redirects, and route aliases. Define precedence explicitly: page override > content metadata > site default, unless source evidence requires another rule.

## 8. Renderer compatibility

A renderer declares supported schema versions, component definitions/versions, block types, binding operators, and design-token capabilities. A page is renderable only if all required contracts are supported. Compatibility validation must report unsupported components and props before deployment; never silently substitute a visually or semantically different component.
