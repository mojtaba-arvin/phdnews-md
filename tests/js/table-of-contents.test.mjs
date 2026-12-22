import assert from "node:assert/strict";
import test from "node:test";
import {
  DEFAULT_HEADER_OFFSET,
  HEADING_OBSERVER_ROOT_MARGIN,
  buildHeadingTree,
  createTableOfContentsController,
  flattenHeadingTree,
  getIdOffset,
  isTableOfContentsActivationKey,
  navigateToHeading,
  observeHeadings,
  openDetails,
  scrollToSection,
} from "../../runtime/interactions/table-of-contents.mjs";

function makeDocument(elements = {}) {
  const document = {
    documentElement: { scrollTop: 300, clientTop: 2 },
    body: { scrollTop: 250, clientTop: 1 },
    getElementById(id) { return elements[id] || null; },
    querySelectorAll(selector) { document.lastSelector = selector; return document.headings || []; },
  };
  return document;
}

function makeWindow({ hash = "", pageYOffset = 500, margin = "24px" } = {}) {
  const window = {
    pageYOffset,
    location: { hash },
    decodeURI,
    getComputedStyle() { return { getPropertyValue(name) { return name === "scroll-margin-top" ? margin : ""; } }; },
    scrollCalls: [],
    scrollTo(options) { this.scrollCalls.push(options); },
  };
  return window;
}

test("getIdOffset includes page scroll, scroll margin, client border and explicit offset", () => {
  const document = makeDocument({ h1: { getBoundingClientRect: () => ({ top: 120 }) } });
  const window = makeWindow({ pageYOffset: 500, margin: "24px" });
  assert.equal(getIdOffset("h1", { document, window, offsetY: 4 }), 590);
});

test("getIdOffset falls back to scroll-snap margin and returns null for missing or invalid IDs", () => {
  const document = makeDocument({ h2: { getBoundingClientRect: () => ({ top: 10 }) } });
  const window = { pageYOffset: 0, getComputedStyle: () => ({ getPropertyValue: (name) => name === "scroll-snap-margin-top" ? "5px" : "" }) };
  assert.equal(getIdOffset("h2", { document, window }), 303);
  assert.equal(getIdOffset("missing", { document, window }), null);
  assert.equal(getIdOffset("", { document, window }), null);
});

test("openDetails opens only a details element", () => {
  const details = { tagName: "DETAILS", open: false };
  const document = makeDocument({ details, section: { tagName: "SECTION" } });
  assert.equal(openDetails("details", { document }), true);
  assert.equal(details.open, true);
  assert.equal(openDetails("section", { document }), false);
  assert.equal(openDetails("missing", { document }), false);
});

test("heading observer uses the source selector and root margin, picks the first intersecting entry and disconnects", () => {
  const headings = [{ id: "id-one" }, { id: "id-two" }];
  const document = makeDocument();
  document.headings = headings;
  let callback;
  let options;
  const observed = [];
  let disconnected = false;
  class FakeObserver {
    constructor(cb, opts) { callback = cb; options = opts; }
    observe(node) { observed.push(node); }
    disconnect() { disconnected = true; }
  }
  const active = [];
  const cleanup = observeHeadings({ document, IntersectionObserver: FakeObserver, onActiveId: id => active.push(id) });
  assert.equal(document.lastSelector, '[id^="id-"]');
  assert.equal(options.rootMargin, HEADING_OBSERVER_ROOT_MARGIN);
  assert.deepEqual(observed, headings);
  callback([{ isIntersecting: true, target: headings[1] }, { isIntersecting: true, target: headings[0] }]);
  callback([{ isIntersecting: false, target: headings[0] }]);
  assert.deepEqual(active, ["id-two"]);
  cleanup();
  assert.equal(disconnected, true);
});

test("heading observer degrades to a no-op without IntersectionObserver", () => {
  assert.doesNotThrow(() => observeHeadings({ document: makeDocument(), IntersectionObserver: null, onActiveId() {} }));
  const cleanup = observeHeadings({ document: null, IntersectionObserver: null, onActiveId: () => {} });
  assert.doesNotThrow(cleanup);
});

test("hash scroll opens details and uses smooth scrolling with computed offset", () => {
  const details = { tagName: "DETAILS", open: false, getBoundingClientRect: () => ({ top: 120 }) };
  const document = makeDocument({ "part one": details });
  const window = makeWindow({ hash: "#part%20one", pageYOffset: 500, margin: "24px" });
  const result = scrollToSection({ location: {}, document, window });
  assert.deepEqual(result, { scrolled: true, mode: "hash", targetId: "part one", top: 594 });
  assert.equal(details.open, true);
  assert.deepEqual(window.scrollCalls, [{ top: 594, behavior: "smooth" }]);
});

test("state-based scroll uses the 62px header offset without smooth behavior", () => {
  const document = makeDocument();
  const window = makeWindow({ hash: "", pageYOffset: 300 });
  const sectionRef = { current: { getBoundingClientRect: () => ({ top: 100 }) } };
  const result = scrollToSection({ location: { state: { sts: true } }, sectionRef, document, window });
  assert.deepEqual(result, { scrolled: true, mode: "state", top: 338 });
  assert.deepEqual(window.scrollCalls, [{ top: 338 }]);
  assert.equal(DEFAULT_HEADER_OFFSET, 62);
});

test("missing and malformed hash targets fail closed", () => {
  const document = makeDocument();
  assert.equal(scrollToSection({ location: {}, document, window: makeWindow({ hash: "#missing" }) }).reason, "target_not_found");
  assert.equal(scrollToSection({ location: {}, document, window: makeWindow({ hash: "#%E0%A4%A" }) }).reason, "invalid_hash");
});

test("SharpNavigate navigates for a different hash and smoothly repositions for the current hash", () => {
  const details = { tagName: "DETAILS", open: false, getBoundingClientRect: () => ({ top: 40 }) };
  const document = makeDocument({ target: details });
  const window = makeWindow({ hash: "#other", pageYOffset: 200, margin: "10px" });
  let prevented = false;
  const destinations = [];
  const first = navigateToHeading({ event: { preventDefault() { prevented = true; } }, hashId: "target", document, window, navigate: path => destinations.push(path) });
  assert.deepEqual(first, { navigated: true, mode: "navigate", targetId: "target" });
  assert.equal(prevented, true);
  assert.equal(details.open, true);
  assert.deepEqual(destinations, ["#target"]);

  window.location.hash = "#target";
  const second = navigateToHeading({ hashId: "target", document, window, navigate: path => destinations.push(path) });
  assert.deepEqual(second, { navigated: true, mode: "smooth", targetId: "target", top: 228 });
  assert.deepEqual(window.scrollCalls, [{ top: 228, behavior: "smooth" }]);
});

test("heading tree preserves H2/H3 hierarchy and extra headings append at root", () => {
  const tree = buildHeadingTree([
    { id: "orphan", text: "ignored", level: 3 },
    { id: "h2-a", text: "A", tagName: "h2" },
    { id: "h3-a", text: "A.1", tagName: "h3" },
    { id: "h2-b", text: "B", level: 2 },
    { id: "h3-b", text: "B.1", level: 3 },
    { id: "h4", text: "ignored", level: 4 },
  ]);
  assert.deepEqual(tree, [
    { id: "h2-a", text: "A", items: [{ id: "h3-a", text: "A.1", items: [] }] },
    { id: "h2-b", text: "B", items: [{ id: "h3-b", text: "B.1", items: [] }] },
  ]);
  assert.equal(flattenHeadingTree(tree, [{ id: "comments", text: "Comments", items: [] }]).length, 3);
});

test("table of contents activation is limited to Enter and Space", () => {
  assert.equal(isTableOfContentsActivationKey("Enter"), true);
  assert.equal(isTableOfContentsActivationKey(" "), true);
  assert.equal(isTableOfContentsActivationKey("ArrowDown"), false);
});

test("table of contents is collapsed by default and exposes deterministic toggle state", () => {
  const toc = createTableOfContentsController();
  assert.equal(toc.expanded, false);
  assert.equal(toc.maxHeight, null);
  assert.equal(toc.toggle(), true);
  assert.equal(toc.maxHeight, "100%");
  assert.equal(toc.toggle(), false);
  assert.equal(toc.setExpanded(true), true);
});
