# Comment and subscription runtime contract

## Evidence boundary

This contract is derived from the pinned legacy source snapshot, not from a live provider response.

- Source component snapshot: `migration/snapshots/source/interaction-components.json`
- Runtime inventory: `migration/reports/source-component-asset-runtime-inventory.md`
- Behavior ledger: `migration/inventory/runtime-behaviors/behavior-contract-ledger.csv`

The source snapshot proves client-side behavior only. It does not prove the Cloudflare Worker implementation, persistence semantics, moderation policy, rate limits, retry safety, or Follow.it provider responses.

## Comment/reply submission: source-observed request

The legacy client sends an HTTP `POST` to the configured `commentApi` URL with a JSON body and `Content-Type: application/json`.

| Field | Required | Source-observed value |
|---|---:|---|
| `p` | yes | `post.pk`, falling back to `964e` when absent/falsy |
| `t` | yes | Editor text; accepted length is 1–280 characters |
| `c` | no | Parent permalink key; omitted when absent or equal to `no` |
| `t0` | no | Default tag name; omitted when absent |

The client does not trim the editor value before checking its length or submitting it. A replacement must not silently introduce trimming or normalization without a separately reviewed product decision.

## Comment/reply submission: observed response handling

The client reads `response.data.hasError`:

- A truthy value is treated as an application-level failure. The editor content remains available and the form displays its retry message.
- A falsy value is treated as success. The optional local `onSubmit` callback is invoked, editor content is cleared, and the form closes.
- A rejected HTTP request or network error is treated as failure. The editor content remains available and the sending state is cleared.

The legacy client does not inspect a response comment identifier, canonical permalink, moderation state, or persisted record. Those fields must not be fabricated in local fakes or treated as verified provider behavior.

## Subscription: source-observed behavior

The legacy subscription modal renders a native HTML form:

- Method: `POST`
- Target: a Follow.it subscription-form endpoint
- Target browsing context: a new tab/window (`_blank`)
- Email input: `type=email`, `name=email`, and required
- Provider activation: the user is instructed to confirm through an email sent by the provider.

The provider endpoint and UX are source-confirmed. Provider availability, validation response, duplicate-subscription behavior, delivery, confirmation links, and subscriber data portability are not verified by the pinned source. Local tests must use an explicitly simulated provider and must not imply live provider verification.

## Implemented local contract tests

1. Accept comment text lengths 1 and 280; reject empty text and text longer than 280.
2. Preserve the exact submitted text, including leading/trailing whitespace.
3. Include the default post key `964e` when the caller has no post key.
4. Omit parent key when absent or equal to `no`; include it otherwise.
5. Omit tag when absent; include it otherwise.
6. Treat a response with truthy `hasError` as an application failure without clearing the editor.
7. Treat a response with falsy `hasError` as success; isolate callback exceptions from submission completion.
8. Treat HTTP/network rejection as failure and always clear the sending state.
9. Validate the native form descriptor and reject unsafe shapes without calling the provider; no provider confirmation/error outcome is simulated or claimed.

## Deliberately unspecified until verified

- Worker request authentication, CORS, rate limiting, idempotency, spam filtering, persistence, moderation, and response schema beyond `hasError`.
- Whether comment submission is safe to retry after an ambiguous timeout.
- Follow.it provider status codes, duplicate handling, confirmation lifecycle, and export/deletion APIs.

These are explicit evidence gaps, not permission to invent API behavior. Keep the comment and subscription adapters replaceable and keep the core local/self-hosted product usable without provider credentials.


## Local/self-hosted adapter behavior

The repository-owned controller preserves the observed request envelope and client states while keeping transport injection explicit:

- Invalid comment input is rejected before transport; the editor text remains available.
- An in-flight duplicate click is rejected locally. This is only a single-process UI guard, not a server-side idempotency guarantee.
- A truthy `hasError` response is an application failure; network errors and timeouts preserve the text and clear the sending state.
- No automatic retry is performed. A manual retry is possible, but an ambiguous timeout may have been accepted by the remote worker; because the source does not prove idempotency, a retry may create a duplicate.
- Success clears the editor. A local callback exception does not reverse a successful transport response.
- The subscription form builder describes the observed native POST/new-tab/required-email form. It validates only the action URL and presence of email; it does not call Follow.it or claim provider availability, delivery, confirmation, or duplicate handling.

These are repository-owned adapter semantics and local test fixtures, not claims about the unverified remote worker or provider.


## Machine-readable local schemas

- `schemas/phdnews/comment-request-v1.schema.json` validates the source-observed POST body fields and 1–280 character text boundary.
- `schemas/phdnews/comment-response-envelope-v1.schema.json` intentionally validates only an object envelope with an unconstrained optional `hasError` field. The pinned client inspects truthiness only; this is not a fabricated worker response schema.
- `schemas/phdnews/subscription-form-v1.schema.json` validates the repository-owned descriptor for the observed native POST/new-tab/required-email form. It does not describe or simulate the provider's response.

The test suite validates builder output against these schemas and rejects unsafe/unsupported shapes. Provider confirmation and provider-error semantics remain unverified and deliberately outside the schema.


## Scope boundary for issue #147

This increment provides a tested local request envelope, response-envelope minimum, submission state controller, and native subscription form descriptor. Issue #147 was closed by the maintainer after PR #260 merged. That closure records the accepted repository-owned contract increment; it does not claim the remote worker's full response, persistence, retry/idempotency behavior, or Follow.it provider confirmation/error semantics are known.


## Consumer integration boundary

`scripts/phdnews_runtime_contracts.py` remains the Python reference contract. The repository now also provides renderer-neutral browser-compatible adapters in `runtime/interactions/discussion-form.mjs` and `runtime/interactions/subscription-form.mjs`, with Node runtime tests. The discussion controller preserves the observed request fields, default post key, text boundary, response truthiness, editor state, and no-auto-retry behavior. The subscription builder preserves the native POST/new-tab/required-email descriptor and modal open/close state without contacting Follow.it.

These adapters are not a rendered page component and are not yet wired into a deployed consumer UI. The remote Cloudflare Worker persistence/idempotency behavior and Follow.it delivery/confirmation semantics remain unverified. Issue #147's closure is not evidence of provider verification. Browser-facing consumer integration and the remaining source-backed page behaviors remain under issue #148. This contract is validated alongside the merged canonical baseline of 717 record-family records and 326 typed relationships (1,043 total); it does not change those counts.
