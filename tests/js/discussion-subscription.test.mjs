import assert from "node:assert/strict";
import test from "node:test";

import {
  COMMENT_POST_KEY_FALLBACK,
  COMMENT_TEXT_MAX_LENGTH,
  buildCommentRequest,
  commentResponseHasError,
  createCommentFetchTransport,
  createDiscussionSubmissionController,
  validateCommentRequest
} from "../../runtime/interactions/discussion-form.mjs";
import {
  buildSubscriptionFormDescriptor,
  createSubscriptionModalController
} from "../../runtime/interactions/subscription-form.mjs";

test("comment request preserves exact text and the source-observed default post key", () => {
  const payload = buildCommentRequest({ text: "  پاسخ  " });
  assert.deepEqual(payload, { p: COMMENT_POST_KEY_FALLBACK, t: "  پاسخ  " });
});

test("comment request includes parent and tag only when present", () => {
  assert.deepEqual(
    buildCommentRequest({ postKey: "post-1", text: "reply", parentKey: "parent-2", defaultTagName: "news" }),
    { p: "post-1", t: "reply", c: "parent-2", t0: "news" }
  );
  assert.deepEqual(
    buildCommentRequest({ postKey: "post-1", text: "reply", parentKey: "no", defaultTagName: "" }),
    { p: "post-1", t: "reply" }
  );
});

test("comment text boundaries are 1 and 280 JavaScript characters", () => {
  assert.equal(buildCommentRequest({ text: "x" }).t.length, 1);
  assert.equal(buildCommentRequest({ text: "x".repeat(COMMENT_TEXT_MAX_LENGTH) }).t.length, 280);
  assert.throws(() => buildCommentRequest({ text: "" }), /between 1 and 280/);
  assert.throws(() => buildCommentRequest({ text: "x".repeat(281) }), /between 1 and 280/);
});

test("comment request rejects unsupported fields and invalid optional values", () => {
  assert.throws(() => validateCommentRequest({ p: "post", t: "text", id: "internal" }), /unsupported/);
  assert.throws(() => validateCommentRequest({ p: "post", t: "text", c: "" }), /non-empty/);
  assert.throws(() => validateCommentRequest({ p: "", t: "text" }), /p must/);
});

test("response error handling mirrors JavaScript truthiness of hasError", () => {
  for (const value of [undefined, null, false, 0, ""]) {
    assert.equal(commentResponseHasError({ hasError: value }), false);
  }
  for (const value of [true, 1, "false", {}, []]) {
    assert.equal(commentResponseHasError({ hasError: value }), true);
  }
  assert.throws(() => commentResponseHasError(null), /must be an object/);
});

test("submission controller clears text only after success and calls the local callback", async () => {
  const sent = [];
  const callbacks = [];
  const controller = createDiscussionSubmissionController({
    transport: async (payload) => {
      sent.push(payload);
      return { hasError: false };
    },
    onSubmit: (text, parentKey) => callbacks.push([text, parentKey])
  });
  assert.equal(await controller.submit({ text: "reply", postKey: "post-1", parentKey: "parent-1" }), "success");
  assert.deepEqual(sent, [{ p: "post-1", t: "reply", c: "parent-1" }]);
  assert.deepEqual(callbacks, [["reply", "parent-1"]]);
  assert.deepEqual(controller.getState(), { text: "", sending: false, error: null });
});

test("application and network failures preserve editor text and clear sending state", async () => {
  const application = createDiscussionSubmissionController({
    transport: async () => ({ hasError: true })
  });
  assert.equal(await application.submit({ text: "keep me" }), "application_error");
  assert.deepEqual(application.getState(), { text: "keep me", sending: false, error: "application_error" });

  const network = createDiscussionSubmissionController({
    transport: async () => { throw new Error("timeout"); }
  });
  assert.equal(await network.submit({ text: "retry manually" }), "network_error");
  assert.deepEqual(network.getState(), { text: "retry manually", sending: false, error: "network_error" });
});

test("invalid input never calls transport and an invalid response is not success", async () => {
  let calls = 0;
  const invalid = createDiscussionSubmissionController({
    transport: async () => { calls += 1; return {}; }
  });
  assert.equal(await invalid.submit({ text: "" }), "invalid_input");
  assert.equal(calls, 0);
  assert.equal(invalid.getState().text, "");

  const invalidResponse = createDiscussionSubmissionController({
    transport: async () => null
  });
  assert.equal(await invalidResponse.submit({ text: "valid" }), "invalid_response");
  assert.equal(invalidResponse.getState().text, "valid");
});

test("duplicate submissions are rejected while the first transport is pending", async () => {
  let resolveTransport;
  const controller = createDiscussionSubmissionController({
    transport: () => new Promise((resolve) => { resolveTransport = resolve; })
  });
  const first = controller.submit({ text: "first" });
  assert.equal(await controller.submit({ text: "second" }), "already_sending");
  resolveTransport({ hasError: false });
  assert.equal(await first, "success");
});

test("a local success callback exception does not reverse successful submission", async () => {
  const controller = createDiscussionSubmissionController({
    transport: async () => ({ hasError: false }),
    onSubmit: () => { throw new Error("local callback"); }
  });
  assert.equal(await controller.submit({ text: "saved" }), "success");
  assert.deepEqual(controller.getState(), { text: "", sending: false, error: null });
});

test("fetch transport posts the source-observed JSON request", async () => {
  let captured;
  const transport = createCommentFetchTransport("https://api.example.test/comments/", {
    fetchImpl: async (url, options) => {
      captured = { url, options };
      return { ok: true, async json() { return { hasError: false }; } };
    }
  });
  const result = await transport({ p: "964e", t: "text" });
  assert.deepEqual(result, { hasError: false });
  assert.equal(captured.url, "https://api.example.test/comments/");
  assert.equal(captured.options.method, "POST");
  assert.equal(captured.options.headers["content-type"], "application/json");
  assert.deepEqual(JSON.parse(captured.options.body), { p: "964e", t: "text" });
  assert.throws(() => createCommentFetchTransport("javascript:alert(1)"), /HTTP\(S\)/);
});

test("subscription descriptor preserves native POST, new-tab, required-email semantics", () => {
  assert.deepEqual(
    buildSubscriptionFormDescriptor({
      actionUrl: "https://follow.example.test/subscription",
      email: "reader@example.test"
    }),
    {
      method: "POST",
      action: "https://follow.example.test/subscription",
      target: "_blank",
      fields: [{ name: "email", type: "email", required: true, value: "reader@example.test" }]
    }
  );
});

test("subscription descriptor rejects unsafe action URLs and empty email", () => {
  for (const actionUrl of ["javascript:alert(1)", "file:///tmp/form", "not a URL"]) {
    assert.throws(() => buildSubscriptionFormDescriptor({ actionUrl, email: "a@b.test" }), /HTTP\(S\)/);
  }
  assert.throws(() => buildSubscriptionFormDescriptor({
    actionUrl: "https://follow.example.test/form",
    email: ""
  }), /email is required/);
  assert.throws(() => buildSubscriptionFormDescriptor({ email: "a@b.test" }), /action URL is required/);
  assert.throws(() => buildSubscriptionFormDescriptor({
    actionUrl: "https://user:secret@follow.example.test/form",
    email: "a@b.test"
  }), /must not embed credentials/);
});

test("subscription modal controller exposes deterministic open, close, and toggle state", () => {
  const modal = createSubscriptionModalController();
  assert.deepEqual(modal.getState(), { isOpen: false });
  assert.deepEqual(modal.open(), { isOpen: true });
  assert.deepEqual(modal.toggle(), { isOpen: false });
  assert.deepEqual(modal.close(), { isOpen: false });
});


test("subscription modal controller honors an initially open state without sharing state", () => {
  const initiallyOpen = createSubscriptionModalController(true);
  const initiallyClosed = createSubscriptionModalController(false);
  assert.deepEqual(initiallyOpen.getState(), { isOpen: true });
  assert.deepEqual(initiallyClosed.getState(), { isOpen: false });
  initiallyOpen.close();
  assert.deepEqual(initiallyOpen.getState(), { isOpen: false });
  assert.deepEqual(initiallyClosed.getState(), { isOpen: false });
});
