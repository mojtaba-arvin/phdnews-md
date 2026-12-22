export function buildSubscriptionFormDescriptor({ actionUrl, email } = {}) {
  if (typeof actionUrl !== "string" || actionUrl.length === 0) {
    throw new TypeError("subscription action URL is required");
  }
  let endpoint;
  try {
    endpoint = new URL(actionUrl);
  } catch {
    throw new TypeError("subscription action URL must be a valid HTTP(S) URL");
  }
  if (!["http:", "https:"].includes(endpoint.protocol) || !endpoint.hostname) {
    throw new TypeError("subscription action URL must be a valid HTTP(S) URL");
  }
  if (endpoint.username || endpoint.password) {
    throw new TypeError("subscription action URL must not embed credentials");
  }
  if (typeof email !== "string" || email.length === 0) {
    throw new TypeError("subscription email is required");
  }
  return {
    method: "POST",
    action: actionUrl,
    target: "_blank",
    fields: [
      { name: "email", type: "email", required: true, value: email }
    ]
  };
}

export function createSubscriptionModalController(initiallyOpen = false) {
  let isOpen = Boolean(initiallyOpen);
  function getState() {
    return { isOpen };
  }
  return {
    getState,
    open() {
      isOpen = true;
      return getState();
    },
    close() {
      isOpen = false;
      return getState();
    },
    toggle() {
      isOpen = !isOpen;
      return getState();
    }
  };
}
