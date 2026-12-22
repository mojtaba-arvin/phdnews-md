import test from "node:test";
import assert from "node:assert/strict";
import {
  buildTwitterShareUrl,
  copyText,
  downloadImage,
  openTwitterShare,
} from "../../runtime/interactions/post-actions.mjs";

function makeDocument() {
  const appended = [];
  return {
    appended,
    body: {
      appendChild(node) { appended.push(node); },
      contains(node) { return appended.includes(node); },
      removeChild(node) { const i = appended.indexOf(node); if (i >= 0) appended.splice(i, 1); },
    },
    createElement(tag) {
      return {
        tag, style: {}, attributes: {}, clicked: false, removed: false,
        setAttribute(name, value) { this.attributes[name] = value; },
        focus() {}, select() {},
        click() { this.clicked = true; },
        remove() { this.removed = true; const i = appended.indexOf(this); if (i >= 0) appended.splice(i, 1); },
      };
    },
    execCommand(command) { return command === "copy"; },
  };
}

test("Twitter intent strips markup/newlines, truncates, and encodes parameters", () => {
  const result = new URL(buildTwitterShareUrl({
    shareUrl: "https://example.test/article?id=7",
    text: "Hello\n<strong>world</strong>!",
    twitterTextLen: 8,
  }));
  assert.equal(result.hostname, "twitter.com");
  assert.equal(result.pathname, "/intent/tweet");
  assert.equal(result.searchParams.get("hashtags"), "پی_اچ_دی_نیوز");
  assert.equal(result.searchParams.get("url"), "https://example.test/article?id=7");
  assert.equal(result.searchParams.get("text"), "Hellowor");
  assert.equal(result.searchParams.get("via"), "");
});

test("copyText prefers the async clipboard API", async () => {
  let copied = "";
  const result = await copyText("https://example.test", {
    clipboard: { async writeText(value) { copied = value; } },
    document: makeDocument(),
  });
  assert.equal(result.status, "success");
  assert.equal(result.method, "clipboard");
  assert.equal(copied, "https://example.test");
});

test("copyText falls back to a temporary textarea", async () => {
  const document = makeDocument();
  const result = await copyText("copy me", { document });
  assert.deepEqual(result, { status: "success", method: "execCommand" });
  assert.equal(document.appended.length, 0);
});

test("copyText reports a rejected clipboard operation", async () => {
  const result = await copyText("copy me", {
    clipboard: { async writeText() { throw new Error("denied"); } },
    document: makeDocument(),
  });
  assert.equal(result.status, "error");
  assert.equal(result.code, "clipboard_rejected");
});

test("downloadImage downloads a blob and restores the button state", async () => {
  const document = makeDocument();
  const states = [];
  const revoked = [];
  const result = await downloadImage("https://example.test/image.png", "image.png", {
    fetchImpl: async (url, options) => {
      assert.equal(url, "https://example.test/image.png");
      assert.equal(options.method, "GET");
      return { ok: true, async blob() { return { type: "image/png" }; } };
    },
    document,
    urlApi: {
      createObjectURL(blob) { assert.equal(blob.type, "image/png"); return "blob:test"; },
      revokeObjectURL(url) { revoked.push(url); },
    },
    scheduleCleanup(callback) { callback(); },
    onState(state) { states.push(state); },
  });
  assert.equal(result.status, "success");
  assert.deepEqual(states, ["loading", "idle"]);
  assert.deepEqual(revoked, ["blob:test"]);
  assert.equal(document.appended.length, 0);
});

test("downloadImage reports HTTP and network failures without leaving loading state", async () => {
  const states = [];
  const deps = {
    document: makeDocument(),
    urlApi: { createObjectURL() { return "blob:test"; }, revokeObjectURL() {} },
    onState(state) { states.push(state); },
  };
  const http = await downloadImage("https://example.test/a.png", "a.png", {
    ...deps, fetchImpl: async () => ({ ok: false, status: 503 }),
  });
  assert.equal(http.code, "http_error");
  const network = await downloadImage("https://example.test/a.png", "a.png", {
    ...deps, fetchImpl: async () => { throw new Error("offline"); },
  });
  assert.equal(network.code, "download_failed");
  assert.deepEqual(states, ["loading", "idle", "loading", "idle"]);
});

test("openTwitterShare opens a safe new tab and removes its temporary anchor", () => {
  const document = makeDocument();
  const result = openTwitterShare({
    shareUrl: "https://example.test/post/1",
    text: "A post",
    document,
  });
  assert.equal(result.status, "opened");
  assert.equal(document.appended.length, 0);
});

test("openTwitterShare reports unavailable browser support", () => {
  assert.equal(openTwitterShare({ shareUrl: "https://example.test" }).code, "share_unavailable");
});
