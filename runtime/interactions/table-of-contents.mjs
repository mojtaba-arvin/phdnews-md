export const HEADING_OBSERVER_ROOT_MARGIN = "90px 0% -80% 0%";
export const DEFAULT_HEADER_OFFSET = 62;

const safeDecodeHash = (hash, decode = decodeURI) => {
  if (typeof hash !== "string" || !hash.startsWith("#")) return "";
  try {
    return decode(hash.slice(1));
  } catch {
    return "";
  }
};

export function getIdOffset(id, {
  document = globalThis.document,
  window = globalThis.window,
  offsetY = 0,
} = {}) {
  if (typeof id !== "string" || id === "" || !document?.getElementById) return null;
  const element = document.getElementById(id);
  if (!element || typeof element.getBoundingClientRect !== "function") return null;

  const scrollTop = window?.pageYOffset || document.documentElement?.scrollTop || document.body?.scrollTop || 0;
  const clientTop = document.documentElement?.clientTop || document.body?.clientTop || 0;
  let scrollMarginTop = "0px";
  try {
    const styles = window?.getComputedStyle?.(element);
    scrollMarginTop = styles?.getPropertyValue?.("scroll-margin-top") ||
      styles?.getPropertyValue?.("scroll-snap-margin-top") || "0px";
  } catch {
    scrollMarginTop = "0px";
  }
  const parsedMargin = Number.parseInt(scrollMarginTop, 10);
  const margin = Number.isFinite(parsedMargin) ? parsedMargin : 0;
  const rectTop = element.getBoundingClientRect().top;
  if (!Number.isFinite(rectTop)) return null;

  return rectTop + scrollTop - margin - clientTop - (Number.isFinite(offsetY) ? offsetY : 0);
}

export function openDetails(id, { document = globalThis.document } = {}) {
  if (typeof id !== "string" || id === "" || !document?.getElementById) return false;
  const element = document.getElementById(id);
  if (!element || element.tagName?.toLowerCase() !== "details") return false;
  element.open = true;
  return true;
}

export function observeHeadings({
  document = globalThis.document,
  IntersectionObserver = globalThis.IntersectionObserver,
  onActiveId,
  selector = '[id^="id-"]',
  rootMargin = HEADING_OBSERVER_ROOT_MARGIN,
} = {}) {
  if (!document?.querySelectorAll || typeof IntersectionObserver !== "function" || typeof onActiveId !== "function") {
    return () => {};
  }

  const observer = new IntersectionObserver((entries) => {
    const visibleIds = [];
    for (const entry of entries || []) {
      if (entry?.isIntersecting && typeof entry.target?.id === "string" && entry.target.id !== "") {
        visibleIds.push(entry.target.id);
      }
    }
    if (visibleIds.length > 0) onActiveId(visibleIds[0]);
  }, { rootMargin });

  Array.from(document.querySelectorAll(selector)).forEach((element) => observer.observe(element));
  return () => observer.disconnect();
}

export function scrollToSection({
  location,
  sectionRef,
  document = globalThis.document,
  window = globalThis.window,
  headerOffset = DEFAULT_HEADER_OFFSET,
} = {}) {
  const hash = window?.location?.hash || "";
  if (hash) {
    const id = safeDecodeHash(hash, window?.decodeURI?.bind(window) || decodeURI);
    if (!id) return { scrolled: false, reason: "invalid_hash" };
    const offset = getIdOffset(id, { document, window });
    if (offset === null) return { scrolled: false, reason: "target_not_found", targetId: id };
    openDetails(id, { document });
    window.scrollTo?.({ top: offset, behavior: "smooth" });
    return { scrolled: true, mode: "hash", targetId: id, top: offset };
  }

  if (location?.state?.sts && sectionRef?.current && typeof sectionRef.current.getBoundingClientRect === "function") {
    const scrollTop = window?.pageYOffset || document?.documentElement?.scrollTop || document?.body?.scrollTop || 0;
    const elementPosition = sectionRef.current.getBoundingClientRect().top;
    const offset = elementPosition + scrollTop - headerOffset;
    window?.scrollTo?.({ top: offset });
    return { scrolled: true, mode: "state", top: offset };
  }

  return { scrolled: false, reason: "no_target" };
}

export function navigateToHeading({
  event,
  hashId,
  document = globalThis.document,
  window = globalThis.window,
  navigate,
} = {}) {
  event?.preventDefault?.();
  if (typeof hashId !== "string" || hashId === "") return { navigated: false, reason: "invalid_target" };
  const currentId = safeDecodeHash(window?.location?.hash || "", window?.decodeURJ?.bind(window) || decodeURI);
  if (!currentId || currentId !== hashId) {
    openDetails(hashId, { document });
    if (typeof navigate !== "function") return { navigated: false, reason: "navigate_unavailable", targetId: hashId };
    navigate(`#${hashId}`);
    return { navigated: true, mode: "navigate", targetId: hashId };
  }

  const offset = getIdOffset(currentId, { document, window });
  if (offset === null) return { navigated: false, reason: "target_not_found", targetId: currentId };
  openDetails(currentId, { document });
  window?.scrollTo?.({ top: offset, behavior: "smooth" });
  return { navigated: true, mode: "smooth", targetId: currentId, top: offset };
}

export function buildHeadingTree(records = []) {
  const roots = [];
  let currentRoot = null;
  for (const record of records) {
    if (!record || typeof record.id !== "string" || record.id === "") continue;
    const level = Number(record.level ?? String(record.tagName ?? record.tag ?? "").replace(/^h/i, ""));
    const heading = { id: record.id, text: record.text ?? "", items: [] };
    if (level === 2) {
      roots.push(heading);
      currentRoot = heading;
    } else if (level === 3 && currentRoot) {
      currentRoot.items.push({ id: heading.id, text: heading.text, items: [] });
    }
  }
  return roots;
}

export function flattenHeadingTree(headings = [], extraHeadings = []) {
  return [...headings, ...extraHeadings];
}

export function isTableOfContentsActivationKey(key) {
  return key === "Enter" || key === " ";
}

export function createTableOfContentsController({ initialExpanded = false } = {}) {
  let expanded = Boolean(initialExpanded);
  return {
    get expanded() { return expanded; },
    toggle() { expanded = !expanded; return expanded; },
    setExpanded(value) { expanded = Boolean(value); return expanded; },
    get maxHeight() { return expanded ? "100%" : null; },
  };
}
