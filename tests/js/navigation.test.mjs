import test from "node:test";
import assert from "node:assert/strict";

import {
  DEFAULT_ACTIVE_NAV_CLASS,
  DEFAULT_FOOTER_NAV_ITEMS,
  DEFAULT_NAVIGATION_PRESENTATION,
  DEFAULT_SOCIAL_LINKS,
  buildTwitterUrl,
  DEFAULT_TOP_NAV_ITEMS,
  buildShareUrl,
  createNavigationController,
  isNavigationItemActive,
  resolveNavigationItem
} from "../../runtime/interactions/navigation.mjs";

test("source-backed top navigation preserves its six ordered active items", () => {
  assert.deepEqual(
    DEFAULT_TOP_NAV_ITEMS.map(({ title, path, toId }) => [title, path, toId]),
    [
      ["اخبار فوق دکتری", "/channels/postdoctoral-research/", "news"],
      ["اخبار آزمون دکتری", "/channels/phd-test/", "news"],
      ["اخبار دکتری بدون آزمون", "/channels/دکتری-بدون-آزمون/", "news"],
      ["اخبار مصاحبه دکتری", "/channels/phd-interview/", "news"],
      ["بحث ها (تبادل نظرات)", "/topics/", null],
      ["منابع استعداد تحصیلی", "/channels/phd-academic-aptitude/", "topics"]
    ]
  );
});

test("source-backed footer inventory preserves all 18 ordered call sites and group context", () => {
  assert.equal(DEFAULT_FOOTER_NAV_ITEMS.length, 18);
  assert.deepEqual(
    DEFAULT_FOOTER_NAV_ITEMS.slice(0, 3).map(item => item.group),
    ["interview", "interview", "academic-aptitude"]
  );
  assert.equal(DEFAULT_FOOTER_NAV_ITEMS[9].toId, "about-phdnews");
  assert.equal(DEFAULT_FOOTER_NAV_ITEMS[17].toId, "آخرین-اخبار-آزمون-دکتری");
  assert.ok(DEFAULT_FOOTER_NAV_ITEMS.every(item => Number.isInteger(item.sourceLine)));
});

test("same-path navigation uses native anchors or scroll-to-top; other paths navigate with source state", () => {
  assert.deepEqual(
    resolveNavigationItem({ currentPath: "/channels/phd-test/", itemPath: "/channels/phd-test/", toId: "news" }),
    { type: "anchor", href: "#news", toId: "news" }
  );
  assert.deepEqual(
    resolveNavigationItem({ currentPath: "/channels/phd-test/", itemPath: "/channels/phd-test/" }),
    { type: "scroll-top" }
  );
  assert.deepEqual(
    resolveNavigationItem({ currentPath: "/channels/phd-test/", itemPath: "/topics/" }),
    { type: "navigate", to: "/topics/", state: { sts: true } }
  );
});

test("navigation path decoding and active matching follow the source contract", () => {
  assert.deepEqual(
    resolveNavigationItem({
      currentPath: "/channels/%D8%AF%DA%A9%D8%AA%D8%B1%DB%8C-%D8%A8%D8%AF%D9%88%D9%86-%D8%A2%D8%B2%D9%85%D9%88%D9%86/",
      itemPath: "/channels/دکتری-بدون-آزمون/",
      toId: "news"
    }),
    { type: "anchor", href: "#news", toId: "news" }
  );
  assert.equal(isNavigationItemActive({ currentPath: "/channels/phd-test/archive/", itemPath: "/channels/phd-test/" }), true);
  assert.equal(isNavigationItemActive({ currentPath: "/topics/", itemPath: "/channels/phd-test/" }), false);
});

test("share URL uses an explicit share path or decoded current route", () => {
  assert.equal(
    buildShareUrl({ siteUrl: "https://phdnews.ir", currentPath: "/channels/%D8%AF%DA%A9%D8%AA%D8%B1%DB%8C/" }),
    "https://phdnews.ir/channels/دکتری/"
  );
  assert.equal(
    buildShareUrl({ siteUrl: "https://phdnews.ir", currentPath: "/ignored/", sharePath: "/shared/abc/" }),
    "https://phdnews.ir/shared/abc/"
  );
});

test("menu and options toggles are independent and outside click closes both", () => {
  const nav = createNavigationController();
  nav.openMenu();
  nav.openOptions();
  assert.deepEqual(nav.getState(), {
    menuOpen: true,
    optionsOpen: true,
    updateAvailable: false,
    hasBack: false
  });
  nav.outsideClick();
  assert.deepEqual(nav.getState(), {
    menuOpen: false,
    optionsOpen: false,
    updateAvailable: false,
    hasBack: false
  });
  nav.toggleMenu();
  nav.toggleMenu();
  nav.toggleOptions();
  assert.deepEqual(nav.getState(), {
    menuOpen: false,
    optionsOpen: true,
    updateAvailable: false,
    hasBack: false
  });
});

test("home and back controls preserve source conditions", () => {
  const calls = [];
  const home = createNavigationController({
    currentPath: "/",
    isHomePage: true,
    goToTop: () => calls.push("top"),
    goToHome: () => calls.push("home")
  });
  assert.equal(home.handleHomeNav(), "scroll-top");

  const route = createNavigationController({
    currentPath: "/topics/",
    isHomePage: false,
    locationStateKey: "history-key",
    goToTop: () => calls.push("top"),
    goToHome: () => calls.push("home"),
    navigate: value => calls.push(value)
  });
  assert.equal(route.handleHomeNav(), "navigate-home");
  assert.equal(route.handleBack(), true);
  assert.deepEqual(calls, ["top", "home", -1]);

  const noHistory = createNavigationController({ currentPath: "/topics/" });
  assert.equal(noHistory.handleBack(), false);
});

test("refresh control reloads only after the update-available marker is set", () => {
  let reloads = 0;
  const nav = createNavigationController({ reload: () => reloads += 1 });
  assert.equal(nav.reloadIfAvailable(), false);
  nav.setUpdateAvailable(true);
  assert.equal(nav.getState().updateAvailable, true);
  assert.equal(nav.reloadIfAvailable(), true);
  assert.equal(reloads, 1);
});

test("selecting a route closes panels and executes only navigable actions", () => {
  const calls = [];
  const nav = createNavigationController({
    currentPath: "/topics/",
    goToTop: () => calls.push("top"),
    navigate: (...args) => calls.push(args)
  });
  nav.openMenu();
  const action = nav.selectItem({ path: "/topics/" });
  assert.deepEqual(action, { type: "scroll-top" });
  assert.deepEqual(nav.getState(), {
    menuOpen: false,
    optionsOpen: false,
    updateAvailable: false,
    hasBack: false
  });
  nav.selectItem({ path: "/channels/phd-test/", toId: "news" });
  assert.deepEqual(calls, [
    "top",
    ["/channels/phd-test/#news", { state: { sts: true } }]
  ]);
});

test("social destinations retain the source-backed LinkedIn and Instagram URLs", () => {
  assert.deepEqual(DEFAULT_SOCIAL_LINKS.map(item => item.href), [
    "https://www.linkedin.com/company/phdnews/",
    "https://www.instagram.com/phdnews.ir/"
  ]);
});


test("navigation presentation metadata preserves all 24 source call-site styles", () => {
  assert.equal(DEFAULT_ACTIVE_NAV_CLASS, "fw-600");
  assert.equal(DEFAULT_NAVIGATION_PRESENTATION.length, 24);
  assert.deepEqual(
    DEFAULT_NAVIGATION_PRESENTATION.map(item => item.sourceLine),
    [...DEFAULT_TOP_NAV_ITEMS, ...DEFAULT_FOOTER_NAV_ITEMS].map(item => item.sourceLine)
  );
  assert.equal(DEFAULT_NAVIGATION_PRESENTATION.find(item => item.sourceLine === 250).selfClosing, false);
  assert.ok(DEFAULT_NAVIGATION_PRESENTATION.find(item => item.sourceLine === 269).containerClass.includes("styleHoverBgDark15"));
});

test("Twitter URL is derived only when the optional site handle is configured", () => {
  assert.equal(buildTwitterUrl({ twitterSite: "phdnews" }), "https://twitter.com/phdnews");
  assert.equal(buildTwitterUrl({}), null);
});
