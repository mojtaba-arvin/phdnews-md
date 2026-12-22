# Renderer-neutral interaction adapters

These modules preserve source-observed interaction contracts without tying the
canonical content repository to React, Gatsby, or a specific UI framework.

## Discussion and replies

- Import buildCommentRequest to construct the exact request envelope.
- Use createCommentFetchTransport(commentApi) with the configured comment API URL.
- Use createDiscussionSubmissionController({ transport, onSubmit }) to manage
  sending, application errors, network errors, editor preservation, and success.
- The request uses the source-observed p, t, optional c, and optional t0 fields.
  The default post key is 964e; text length is 1–280 JavaScript characters and
  is not trimmed.
- No automatic retry is performed. The remote worker's idempotency and
  persistence behavior are not verified; a manual retry after an ambiguous
  timeout may create a duplicate.

Example integration:

    import {
      createCommentFetchTransport,
      createDiscussionSubmissionController
    } from "./discussion-form.mjs";

    const controller = createDiscussionSubmissionController({
      transport: createCommentFetchTransport(commentApi),
      onSubmit: (text, parentKey) => refreshDiscussion(text, parentKey)
    });

    const result = await controller.submit({
      postKey: post?.pk,
      text: editorValue,
      parentKey: parentPermalinkKey,
      defaultTagName
    });
    const state = controller.getState();

## Email subscription

- buildSubscriptionFormDescriptor({ actionUrl, email }) returns the
  source-observed native POST form descriptor: target _blank, one required
  email field, and the configured Follow.it action URL.
- createSubscriptionModalController() provides deterministic open/close/toggle
  state for a UI adapter.
- The builder does not call Follow.it, submit the form, or claim delivery,
  confirmation, duplicate handling, or provider availability. Render the
  descriptor as a native form so browser email validation and the provider's
  own confirmation flow remain in control.

## Verification boundary

tests/js/discussion-subscription.test.mjs is executed by
tests/test_discussion_subscription_runtime.py as part of the repository test
suite. These tests exercise local adapters and injected transports only; they
do not contact the Cloudflare Worker or Follow.it.
