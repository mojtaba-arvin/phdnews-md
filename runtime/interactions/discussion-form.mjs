export const COMMENT_POST_KEY_FALLBACK = "964e";
export const COMMENT_TEXT_MIN_LENGTH = 1;
export const COMMENT_TEXT_MAX_LENGTH = 280;

const COMMENT_REQUEST_FIELDS = new Set(["p", "t", "c", "t0"]);

export function validateCommentRequest(payload) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw new TypeError("comment request must be an object");
  }
  const extra = Object.keys(payload).filter((key) => !COMMENT_REQUEST_FIELDS.has(key));
  if (extra.length) throw new TypeError("unsupported comment request fields: " + extra.sort().join(", "));
  if (!Object.hasOwn(payload, "p") || !Object.hasOwn(payload, "t")) {
    throw new TypeError("comment request requires p and t");
  }
  if (typeof payload.p !== "string" || payload.p.length === 0) {
    throw new TypeError("p must be a non-empty string");
  }
  if (
    typeof payload.t !== "string" ||
    payload.t.length < COMMENT_TEXT_MIN_LENGTH ||
    payload.t.length > COMMENT_TEXT_MAX_LENGTH
  ) {
    throw new RangeError("t must contain between 1 and 280 characters");
  }
  for (const field of ["c", "t0"]) {
    if (Object.hasOwn(payload, field) && (typeof payload[field] !== "string" || payload[field].length === 0)) {
      throw new TypeError(field + " must be a non-empty string when present");
    }
  }
}

export function buildCommentRequest({
  postKey,
  text,
  parentKey,
  defaultTagName
} = {}) {
  const payload = {
    p: postKey || COMMENT_POST_KEY_FALLBACK,
    t: text
  };
  if (parentKey && parentKey !== "no") payload.c = parentKey;
  if (defaultTagName) payload.t0 = defaultTagName;
  validateCommentRequest(payload);
  return payload;
}

export function commentResponseHasError(response) {
  if (!response || typeof response !== "object" || Array.isArray(response)) {
    throw new TypeError("comment response data must be an object");
  }
  return Boolean(response.hasError);
}

export function createCommentFetchTransport(commentApi, { fetchImpl = globalThis.fetch } = {}) {
  let endpoint;
  try {
    endpoint = new URL(commentApi);
  } catch {
    throw new TypeError("comment API must be a valid HTTP(S) URL");
  }
  if (!["http:", "https:"].includes(endpoint.protocol) || !endpoint.hostname) {
    throw new TypeError("comment API must be a valid HTTP(S) URL");
  }
  if (typeof fetchImpl !== "function") throw new TypeError("a fetch implementation is required");

  return async function sendComment(payload) {
    const response = await fetchImpl(commentApi, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (!response || !response.ok) {
      throw new Error("comment API request failed");
    }
    return response.json();
  };
}

export function createDiscussionSubmissionController({ transport, onSubmit } = {}) {
  if (typeof transport !== "function") throw new TypeError("a comment transport is required");
  let text = "";
  let sending = false;
  let error = null;
  let inFlight = false;

  function getState() {
    return { text, sending, error };
  }

  async function submit(input = {}) {
    if (inFlight) return "already_sending";
    inFlight = true;
    text = input.text;

    let payload;
    try {
      payload = buildCommentRequest(input);
    } catch {
      error = "invalid_input";
      inFlight = false;
      return "invalid_input";
    }

    sending = true;
    error = null;
    try {
      let response;
      try {
        response = await transport(payload);
      } catch {
        error = "network_error";
        return "network_error";
      }

      let failed;
      try {
        failed = commentResponseHasError(response);
      } catch {
        error = "invalid_response";
        return "invalid_response";
      }
      if (failed) {
        error = "application_error";
        return "application_error";
      }

      text = "";
      error = null;
      if (typeof onSubmit === "function") {
        try {
          onSubmit(input.text, input.parentKey);
        } catch {
          // A local callback failure must not undo a successful provider response.
        }
      }
      return "success";
    } finally {
      sending = false;
      inFlight = false;
    }
  }

  return { getState, submit };
}
