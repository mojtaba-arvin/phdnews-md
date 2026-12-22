import assert from "node:assert/strict";
import test from "node:test";
import { buildResponsiveLayoutDescriptor } from "../../runtime/interactions/responsive-layout.mjs";

const contract = {
  id: "responsive_contract:legacy-style-module",
  name: "Legacy style module",
  rules: [
    { id: "avatar-355", state: "active", query: "@media only screen and (max-width : 355px)", source_path: "all.module.scss", line_start: 700, line_end: 724, breakpoint_ids: ["design_token:breakpoint.max-width-355px"], source_excerpt: ".style-avatar-col { min-width: 32px; } .style-avatar-img { width: 32px; }" },
    { id: "action-315", state: "active", query: "@media only screen and (max-width : 315px)", source_path: "all.module.scss", line_start: 859, line_end: 863, breakpoint_ids: ["design_token:breakpoint.max-width-315px"], source_excerpt: ".style-action-btn-text { display: none; }" },
    { id: "wide-2100", state: "active", query: "@media only screen and (min-width : 2100px)", source_path: "all.module.scss", line_start: 2000, line_end: 2010, breakpoint_ids: ["design_token:breakpoint.min-width-2100px"], source_excerpt: ".style-wide-layout { max-width: 1800px; }" },
    { id: "commented-355", state: "commented_out", query: "@media only screen and (max-width : 355px)", source_path: "all.module.scss", line_start: 1233, line_end: 1240, breakpoint_ids: ["design_token:breakpoint.max-width-355px"], source_excerpt: ".style-old-layout { display: none; }" },
    { id: "footer-scroll", state: "documented_behavior", query: "footer action strip horizontally scrollable", source_path: "navigation-structure.json", line_start: 1, line_end: 1, breakpoint_ids: [], source_excerpt: "footer_action_strip: horizontally scrollable at smaller widths" },
    { id: "print-only", state: "active", query: "@media print", source_path: "all.module.scss", line_start: 3000, line_end: 3005, breakpoint_ids: [], source_excerpt: ".style-print { display: block; }" },
  ],
};

const tokens = [
  { token_name: "sass.fs-16", value: "16px" },
  { token_name: "breakpoint.max-width-355px", value: "355px" },
  { token_name: "sass.header-z-index", value: 100 },
];

test("matches max-width rules inclusively and returns their source selectors", () => {
  const result = buildResponsiveLayoutDescriptor({ viewportWidth: 355, responsiveContracts: [contract] });
  assert.deepEqual(result.activeRules.map((rule) => rule.id), ["avatar-355"]);
  assert.deepEqual(result.activeRules[0].selectors, ["style-avatar-col", "style-avatar-img"]);
  assert.deepEqual(result.breakpointIds, ["design_token:breakpoint.max-width-355px"]);
});

test("matches multiple max-width rules when viewport is below both thresholds", () => {
  const result = buildResponsiveLayoutDescriptor({ viewportWidth: 300, responsiveContracts: [contract] });
  assert.deepEqual(result.activeRules.map((rule) => rule.id), ["avatar-355", "action-315"]);
});

test("matches min-width rules inclusively", () => {
  const result = buildResponsiveLayoutDescriptor({ viewportWidth: 2100, responsiveContracts: [contract] });
  assert.deepEqual(result.activeRules.map((rule) => rule.id), ["wide-2100"]);
});

test("returns documented behavior separately and excludes commented-out rules", () => {
  const result = buildResponsiveLayoutDescriptor({ viewportWidth: 500, responsiveContracts: [contract] });
  assert.deepEqual(result.documentedRules.map((rule) => rule.id), ["footer-scroll"]);
  assert.equal(result.excludedRuleCount, 1);
  assert.equal(result.activeRules.some((rule) => rule.id === "commented-355"), false);
});

test("reports active media queries it cannot safely interpret", () => {
  const result = buildResponsiveLayoutDescriptor({ viewportWidth: 500, responsiveContracts: [contract] });
  assert.deepEqual(result.unresolvedRules.map((rule) => [rule.id, rule.reason]), [["print-only", "unsupported_media_query"]]);
});

test("maps canonical design tokens to deterministic CSS variable names", () => {
  const result = buildResponsiveLayoutDescriptor({ viewportWidth: 900, designTokens: tokens });
  assert.deepEqual(result.cssVariables, {
    "--phdnews-breakpoint-max-width-355px": "355px",
    "--phdnews-sass-fs-16": "16px",
    "--phdnews-sass-header-z-index": 100,
  });
});

test("surfaces conflicting token values instead of silently overwriting them", () => {
  const result = buildResponsiveLayoutDescriptor({
    viewportWidth: 900,
    designTokens: [...tokens, { token_name: "sass.fs-16", value: "17px" }],
  });
  assert.equal(result.tokenConflicts.length, 1);
  assert.equal(result.tokenConflicts[0].variable, "--phdnews-sass-fs-16");
});

test("rejects invalid viewport widths", () => {
  assert.throws(() => buildResponsiveLayoutDescriptor({ viewportWidth: -1 }), RangeError);
  assert.throws(() => buildResponsiveLayoutDescriptor({ viewportWidth: NaN }), RangeError);
});
