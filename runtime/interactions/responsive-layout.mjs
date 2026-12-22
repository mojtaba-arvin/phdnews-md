function parseWidthQuery(query) {
  if (typeof query !== "string") return null;
  const matches = [...query.matchAll(/\((max|min)-width\s*:\s*(\d+)px\)/gi)];
  if (matches.length === 0) return null;
  const residue = query
    .replace(/@media/gi, "")
    .replace(/only/gi, "")
    .replace(/screen/gi, "")
    .replace(/and/gi, "")
    .replace(/\((max|min)-width\s*:\s*\d+px\)/gi, "")
    .replace(/[\s:]/g, "");
  if (residue) return null;

  const range = {};
  for (const match of matches) {
    const dimension = match[1].toLowerCase() === "max" ? "maxWidth" : "minWidth";
    const value = Number(match[2]);
    if (range[dimension] !== undefined && range[dimension] !== value) return null;
    range[dimension] = value;
  }
  return range;
}

function matchesWidth(width, range) {
  return (range.minWidth === undefined || width >= range.minWidth)
    && (range.maxWidth === undefined || width <= range.maxWidth);
}

function selectorsFromExcerpt(excerpt) {
  if (typeof excerpt !== "string") return [];
  return [...new Set([...excerpt.matchAll(/\.([A-Za-z_][A-Za-z0-9_-]*)/g)].map((match) => match[1]))].sort();
}

function cssVariableName(tokenName) {
  const normalized = String(tokenName ?? "")
    .toLowerCase()
    .replace(/[^a-z0-9-]+/g, "-")
    .replace(/^-+|-+$/g, "");
  return normalized ? `--phdnews-${normalized}` : null;
}

function normalizeTokens(designTokens) {
  const values = {};
  const conflicts = [];
  for (const token of designTokens) {
    const name = token?.token_name ?? token?.id?.replace(/^design_token:/, "");
    const variable = cssVariableName(name);
    if (!variable || token?.value === undefined) continue;
    if (Object.hasOwn(values, variable) && values[variable] !== token.value) {
      conflicts.push({ variable, values: [values[variable], token.value] });
      continue;
    }
    values[variable] = token.value;
  }
  return { values: Object.fromEntries(Object.entries(values).sort(([a], [b]) => a.localeCompare(b))), conflicts };
}

export function buildResponsiveLayoutDescriptor({ viewportWidth, responsiveContracts = [], designTokens = [] } = {}) {
  if (!Number.isFinite(viewportWidth) || viewportWidth < 0) {
    throw new RangeError("viewportWidth must be a finite non-negative number");
  }

  const activeRules = [];
  const documentedRules = [];
  const unresolvedRules = [];
  const breakpointIds = new Set();
  let excludedRuleCount = 0;

  for (const contract of responsiveContracts) {
    for (const rule of contract?.rules ?? []) {
      const state = rule?.state;
      if (state === "commented_out" || state === "inactive") {
        excludedRuleCount += 1;
        continue;
      }
      const base = {
        contractId: contract.id ?? null,
        contractName: contract.name ?? null,
        id: rule.id ?? null,
        state: state ?? "unknown",
        query: rule.query ?? null,
        sourcePath: rule.source_path ?? null,
        lineStart: rule.line_start ?? null,
        lineEnd: rule.line_end ?? null,
        selectors: selectorsFromExcerpt(rule.source_excerpt),
        sourceExcerpt: rule.source_excerpt ?? null,
        breakpointIds: [...(rule.breakpoint_ids ?? [])],
      };

      if (state === "documented_behavior") {
        documentedRules.push(base);
        continue;
      }
      if (state !== "active") {
        unresolvedRules.push({ ...base, reason: "unsupported_rule_state" });
        continue;
      }

      const range = parseWidthQuery(rule.query);
      if (!range) {
        unresolvedRules.push({ ...base, reason: "unsupported_media_query" });
        continue;
      }
      if (matchesWidth(viewportWidth, range)) {
        activeRules.push(base);
        for (const id of base.breakpointIds) breakpointIds.add(id);
      }
    }
  }

  const tokens = normalizeTokens(designTokens);
  const sortRules = (a, b) => String(a.sourcePath).localeCompare(String(b.sourcePath))
    || Number(a.lineStart ?? 0) - Number(b.lineStart ?? 0)
    || String(a.id).localeCompare(String(b.id));

  return {
    viewportWidth,
    activeRules: activeRules.sort(sortRules),
    documentedRules: documentedRules.sort(sortRules),
    unresolvedRules: unresolvedRules.sort(sortRules),
    breakpointIds: [...breakpointIds].sort(),
    excludedRuleCount,
    cssVariables: tokens.values,
    tokenConflicts: tokens.conflicts,
  };
}
