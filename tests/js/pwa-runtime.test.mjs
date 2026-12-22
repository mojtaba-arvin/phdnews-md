import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import vm from "node:vm";

const ORIGIN = "https://phdnews.test";
const workerSource = await readFile(new URL("../../runtime/pwa/sw.js", import.meta.url), "utf8");

function requestKey(request) {
  const value = typeof request === "string" ? request : request.url;
  return new URL(value, ORIGIN).href;
}

function createHarness({ online = true, failIndexedDbWrites = false, failCacheWrites = false } = {}) {
  const listeners = {};
  const stores = new Map();
  const resourceRows = new Map();
  const fetchCalls = [];
  let skipWaitingCalls = 0;
  let claimCalls = 0;

  function makeCache(name) {
    if (!stores.has(name)) stores.set(name, new Map());
    const rows = stores.get(name);
    return {
      async addAll(urls) {
        for (const url of urls) rows.set(requestKey(url), new Response(url));
      },
      async match(request) {
        const response = rows.get(requestKey(request));
        return response ? response.clone() : undefined;
      },
      async put(request, response) {
        if (failCacheWrites) throw new Error("QuotaExceededError");
        rows.set(requestKey(request), response.clone());
      }
    };
  }

  const caches = {
    async open(name) {
      return makeCache(name);
    },
    async match(request) {
      for (const name of stores.keys()) {
        const response = await makeCache(name).match(request);
        if (response) return response;
      }
      return undefined;
    },
    async keys() {
      return [...stores.keys()];
    },
    async delete(name) {
      return stores.delete(name);
    }
  };

  const db = {
    objectStoreNames: { contains: () => true },
    createObjectStore() {},
    transaction(_storeName, _mode) {
      const transaction = { error: null };
      transaction.objectStore = () => ({
        put(value, key) {
          if (failIndexedDbWrites) {
            transaction.error = new Error("QuotaExceededError");
            queueMicrotask(() => {
              transaction.onerror?.();
              transaction.onabort?.();
            });
            return;
          }
          resourceRows.set(key, value);
          queueMicrotask(() => transaction.oncomplete?.());
        },
        get(key) {
          const request = {};
          queueMicrotask(() => {
            request.result = resourceRows.get(key);
            request.onsuccess?.();
          });
          queueMicrotask(() => transaction.oncomplete?.());
          return request;
        },
        clear() {
          resourceRows.clear();
          queueMicrotask(() => transaction.oncomplete?.());
        }
      });
      return transaction;
    },
    close() {}
  };

  const indexedDB = {
    open() {
      const request = {};
      queueMicrotask(() => {
        request.result = db;
        request.onupgradeneeded?.();
        request.onsuccess?.();
      });
      return request;
    }
  };

  async function fetchStub(request) {
    fetchCalls.push(requestKey(request));
    if (!online) throw new TypeError("Failed to fetch");
    return new Response("network:" + requestKey(request), { status: 200 });
  }

  const self = {
    location: { origin: ORIGIN },
    __PHDNEWS_PRECACHE_URLS: [],
    addEventListener(name, callback) {
      listeners[name] = callback;
    },
    async skipWaiting() {
      skipWaitingCalls += 1;
    },
    clients: {
      async claim() {
        claimCalls += 1;
      }
    }
  };

  vm.runInNewContext(workerSource, {
    self,
    caches,
    indexedDB,
    fetch: fetchStub,
    URL,
    URLSearchParams,
    Promise,
    Response,
    Error,
    TypeError
  }, { filename: "runtime/pwa/sw.js" });

  return {
    listeners,
    caches,
    fetchCalls,
    async install() {
      let pending;
      listeners.install({ waitUntil(value) { pending = value; } });
      await pending;
    },
    async activate() {
      let pending;
      listeners.activate({ waitUntil(value) { pending = value; } });
      await pending;
    },
    async message(data) {
      let pending;
      listeners.message({ data, waitUntil(value) { pending = value; } });
      return pending ? pending : undefined;
    },
    fetch(request) {
      let response;
      let background;
      listeners.fetch({
        request,
        respondWith(value) { response = Promise.resolve(value); },
        waitUntil(value) { background = Promise.resolve(value); }
      });
      return { response, background };
    },
    get skipWaitingCalls() { return skipWaitingCalls; },
    get claimCalls() { return claimCalls; }
  };
}

test("install precaches the app shell and activate removes only obsolete PWA caches", async () => {
  const harness = createHarness();
  await harness.install();
  assert.equal(harness.skipWaitingCalls, 1);
  for (const path of ["/", "/offline.html", "/manifest.webmanifest"]) {
    assert.ok(await harness.caches.match(path), "expected precache entry " + path);
  }

  await harness.caches.open("phdnews-pwa-static-v0");
  await harness.caches.open("unrelated-cache");
  await harness.activate();
  const keys = await harness.caches.keys();
  assert.ok(!keys.includes("phdnews-pwa-static-v0"));
  assert.ok(keys.includes("unrelated-cache"));
  assert.equal(harness.claimCalls, 1);
});

test("offline navigation serves the shell only when every registered route resource is cached", async () => {
  const harness = createHarness({ online: false });
  await harness.install();
  assert.equal(await harness.message({
    gatsbyApi: "setPathResources",
    path: "/article/one",
    resources: ["/data/articles/index.json", "/static/app.css"]
  }), true);

  const data = await harness.caches.open("phdnews-pwa-data-v1");
  const assets = await harness.caches.open("phdnews-pwa-static-v1");
  await data.put("/data/articles/index.json", new Response("article-index"));
  await assets.put("/static/app.css", new Response("app-css"));

  const cached = harness.fetch({ url: ORIGIN + "/article/one?source=offline", method: "GET", mode: "navigate" });
  assert.equal(await (await cached.response).text(), "/offline.html");

  await harness.message({
    gatsbyApi: "setPathResources",
    path: "/article/missing",
    resources: ["/data/articles/missing.json"]
  });
  const missing = harness.fetch({ url: ORIGIN + "/article/missing", method: "GET", mode: "navigate" });
  await assert.rejects(missing.response, /Failed to fetch/);
  assert.ok(harness.fetchCalls.includes(ORIGIN + "/article/missing"));
});

test("route resource registration rejects cross-origin input and degrades safely on IndexedDB quota errors", async () => {
  const invalid = createHarness();
  assert.equal(await invalid.message({
    gatsbyApi: "setPathResources",
    path: "/article",
    resources: ["https://outside.example/resource.json"]
  }), false);

  const quota = createHarness({ failIndexedDbWrites: true });
  assert.equal(await quota.message({
    gatsbyApi: "setPathResources",
    path: "/article",
    resources: ["/data/articles/index.json"]
  }), false);
});

test("CacheFirst keeps successful network responses available when Cache Storage writes fail", async () => {
  const harness = createHarness({ failCacheWrites: true });
  const result = harness.fetch({
    url: ORIGIN + "/static/app.js",
    method: "GET",
    mode: "same-origin"
  });
  assert.match(await (await result.response).text(), /^network:/);
  assert.equal(harness.fetchCalls.length, 1);
});

test("StaleWhileRevalidate serves cached data and tolerates offline cache misses", async () => {
  const harness = createHarness();
  const data = await harness.caches.open("phdnews-pwa-data-v1");
  await data.put("/page-data/article.json", new Response("cached-version"));

  const result = harness.fetch({
    url: ORIGIN + "/page-data/article.json",
    method: "GET",
    mode: "same-origin"
  });
  assert.equal(await (await result.response).text(), "cached-version");
  await result.background;
  assert.match(await (await data.match("/page-data/article.json")).text(), /^network:/);

  const offline = createHarness({ online: false });
  const missing = offline.fetch({
    url: ORIGIN + "/page-data/missing.json",
    method: "GET",
    mode: "same-origin"
  });
  const unavailable = await missing.response;
  assert.equal(unavailable.status, 503);
});

test("worker API controls are bounded and only same-origin GET requests are intercepted", async () => {
  const harness = createHarness();
  const unknown = harness.fetch({
    url: ORIGIN + "/.gatsby-plugin-offline:unknown",
    method: "GET",
    mode: "same-origin"
  });
  assert.equal((await unknown.response).status, 404);

  const disabled = await harness.message({ gatsbyApi: "disableOfflineShell" });
  assert.equal(disabled, undefined);
  const external = harness.fetch({
    url: "https://outside.example/app.js",
    method: "GET",
    mode: "cors"
  });
  assert.equal(external.response, undefined);

  const post = harness.fetch({
    url: ORIGIN + "/static/app.js",
    method: "POST",
    mode: "same-origin"
  });
  assert.equal(post.response, undefined);
});


const registrationSource = await readFile(new URL("../../runtime/pwa/register.js", import.meta.url), "utf-8");
function loadRegistrationHelpers() {
  const script = registrationSource.replace(/^export /gm, "") +
    "\nglobalThis.__pwa = { registerPwa, watchForUpdateAndReload, sendPwaMessage };";
  const context = {};
  vm.runInNewContext(script, context, { filename: "runtime/pwa/register.js" });
  return context.__pwa;
}

test("registration observes installing workers and tolerates an offline update check", async () => {
  const pwa = loadRegistrationHelpers();
  const registrationListeners = {};
  const workerListeners = {};
  const events = [];
  const ready = [];
  const attributes = {};
  const root = {
    getAttribute(name) { return attributes[name] || null; },
    setAttribute(name, value) { attributes[name] = value; },
    dispatchEvent(event) { events.push(event); }
  };
  const worker = {
    state: "installing",
    addEventListener(name, callback) { workerListeners[name] = callback; }
  };
  let updateCalls = 0;
  let registerArgs;
  const registration = {
    installing: worker,
    waiting: null,
    addEventListener(name, callback) { registrationListeners[name] = callback; },
    async update() {
      updateCalls += 1;
      throw new Error("offline");
    }
  };
  const serviceWorker = {
    controller: {},
    async register(url, options) {
      registerArgs = { url, options };
      return registration;
    }
  };
  class CustomEvent {
    constructor(type, options) {
      this.type = type;
      this.detail = options.detail;
    }
  }

  const result = await pwa.registerPwa({
    navigator: { serviceWorker },
    document: { querySelector: () => root, documentElement: root },
    window: { CustomEvent },
    onUpdateReady(value) { ready.push(value); }
  });

  assert.equal(result.status, "registered");
  assert.equal(registerArgs.url, "/sw.js");
  assert.equal(registerArgs.options.scope, "/");
  assert.equal(updateCalls, 1);
  registrationListeners.updatefound();
  worker.state = "installed";
  workerListeners.statechange();
  assert.equal(root.getAttribute("data-update-available"), "true");
  assert.equal(events[0].type, "phdnews:pwa-update-ready");
  assert.equal(events[0].detail.registration, registration);
  assert.deepEqual(ready, [registration]);
});

test("waiting-worker readiness, update polling, and message sending are deterministic", async () => {
  const pwa = loadRegistrationHelpers();
  const attributes = {};
  const root = {
    getAttribute(name) { return attributes[name] || null; },
    setAttribute(name, value) { attributes[name] = value; },
    dispatchEvent() {}
  };
  const registration = {
    waiting: {},
    addEventListener() {},
    async update() {}
  };
  const serviceWorker = {
    controller: {},
    async register() { return registration; }
  };
  let timerCallback;
  let timerDelay;
  let cleared = 0;
  let reloaded = 0;
  const win = {
    CustomEvent: class CustomEvent {
      constructor(type, options) {
        this.type = type;
        this.detail = options.detail;
      }
    },
    setInterval(callback, delay) {
      timerCallback = callback;
      timerDelay = delay;
      return 17;
    },
    clearInterval(id) {
      assert.equal(id, 17);
      cleared += 1;
    },
    location: { reload() { reloaded += 1; } }
  };

  const result = await pwa.registerPwa({
    navigator: { serviceWorker },
    document: { querySelector: () => root, documentElement: root },
    window: win
  });
  assert.equal(result.status, "registered");
  assert.equal(root.getAttribute("data-update-available"), "true");

  const dispose = pwa.watchForUpdateAndReload({
    window: win,
    document: { querySelector: () => root, documentElement: root },
    intervalMs: 500
  });
  assert.equal(timerDelay, 500);
  timerCallback();
  assert.equal(reloaded, 1);
  assert.equal(cleared, 1);
  dispose();
  assert.equal(cleared, 2);

  const messages = [];
  assert.equal(pwa.sendPwaMessage({ type: "setPathResources" }, { controller: null }), false);
  assert.equal(pwa.sendPwaMessage(
    { type: "setPathResources" },
    { controller: { postMessage(value) { messages.push(value); } } }
  ), true);
  assert.deepEqual(messages, [{ type: "setPathResources" }]);
});
