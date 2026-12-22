export function buildTwitterShareUrl({
  shareUrl,
  text = "",
  twitterTextLen = 280,
  hashtags = "پی_اچ_دی_نیوز",
}) {
  const target = new URL(shareUrl);
  if (!["http:", "https:"].includes(target.protocol)) {
    throw new TypeError("shareUrl must use HTTP or HTTPS");
  }
  const limit = Math.max(0, Number(twitterTextLen) || 0);
  const cleanText = String(text || "").replace(/(\n|\r|<[^>]+>)/g, "").slice(0, limit);
  const params = new URLSearchParams({
    hashtags,
    url: target.toString(),
    via: "",
    text: cleanText,
  });
  return "https://twitter.com/intent/tweet?" + params.toString();
}

export async function copyText(text, { clipboard, document } = {}) {
  if (typeof text !== "string" || text.length === 0) {
    return { status: "error", code: "empty_text" };
  }
  if (clipboard && typeof clipboard.writeText === "function") {
    try {
      await clipboard.writeText(text);
      return { status: "success", method: "clipboard" };
    } catch (error) {
      return { status: "error", code: "clipboard_rejected", error };
    }
  }
  if (!document || !document.body || typeof document.createElement !== "function") {
    return { status: "error", code: "clipboard_unavailable" };
  }
  let field;
  try {
    field = document.createElement("textarea");
    field.value = text;
    field.setAttribute("readonly", "");
    field.style.position = "fixed";
    field.style.left = "-9999px";
    document.body.appendChild(field);
    field.focus();
    field.select();
    if (typeof document.execCommand !== "function" || !document.execCommand("copy")) {
      return { status: "error", code: "fallback_copy_failed" };
    }
    return { status: "success", method: "execCommand" };
  } catch (error) {
    return { status: "error", code: "fallback_copy_failed", error };
  } finally {
    if (field && typeof field.remove === "function") field.remove();
    else if (field && document.body.contains(field)) document.body.removeChild(field);
  }
}

export async function downloadImage(src, filename, {
  fetchImpl,
  document,
  urlApi,
  scheduleCleanup = (callback) => setTimeout(callback, 0),
  onState = () => {},
} = {}) {
  if (!src || !filename || typeof fetchImpl !== "function" ||
      !document || !document.body || typeof document.createElement !== "function" ||
      !urlApi || typeof urlApi.createObjectURL !== "function") {
    return { status: "error", code: "invalid_input" };
  }
  let objectUrl;
  let anchor;
  onState("loading");
  try {
    const response = await fetchImpl(src, { method: "GET" });
    if (!response || !response.ok) {
      return { status: "error", code: "http_error", httpStatus: response && response.status };
    }
    const blob = await response.blob();
    objectUrl = urlApi.createObjectURL(blob);
    anchor = document.createElement("a");
    anchor.href = objectUrl;
    anchor.download = filename;
    anchor.style.display = "none";
    document.body.appendChild(anchor);
    anchor.click();
    return { status: "success" };
  } catch (error) {
    return { status: "error", code: "download_failed", error };
  } finally {
    if (anchor && typeof anchor.remove === "function") anchor.remove();
    if (objectUrl) scheduleCleanup(() => urlApi.revokeObjectURL(objectUrl));
    onState("idle");
  }
}

export function openTwitterShare({ shareUrl, text = "", twitterTextLen = 280, document } = {}) {
  if (!document || !document.body || typeof document.createElement !== "function") {
    return { status: "error", code: "share_unavailable" };
  }
  let anchor;
  try {
    const intentUrl = buildTwitterShareUrl({ shareUrl, text, twitterTextLen });
    anchor = document.createElement("a");
    anchor.href = intentUrl;
    anchor.target = "_blank";
    anchor.rel = "noopener noreferrer";
    anchor.style.display = "none";
    document.body.appendChild(anchor);
    anchor.click();
    return { status: "opened", url: intentUrl };
  } catch (error) {
    return { status: "error", code: "share_failed", error };
  } finally {
    if (anchor && typeof anchor.remove === "function") anchor.remove();
  }
}
