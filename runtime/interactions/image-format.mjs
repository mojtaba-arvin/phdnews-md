export const NO_WEBP_SUPPORTED_CLASS = "no-webp-supported";

const isNonEmptySource = (value) => typeof value === "string" && value.trim().length > 0;

export async function detectWebpSupport({ document = globalThis.document } = {}) {
  if (!document || typeof document.createElement !== "function") return false;

  let canvas;
  try {
    canvas = document.createElement("canvas");
    if (!canvas || typeof canvas.toDataURL !== "function") return false;
    return /^data:image\/webp[;,]/i.test(canvas.toDataURL("image/webp"));
  } catch {
    return false;
  }
}

export async function applyWebpSupportClass({
  document = globalThis.document,
  detector = () => detectWebpSupport({ document }),
  className = NO_WEBP_SUPPORTED_CLASS,
} = {}) {
  const classList = document?.body?.classList;
  if (!classList || typeof classList.add !== "function" || typeof classList.remove !== "function" ||
      typeof className !== "string" || className.trim() === "") {
    return { supported: false, applied: false };
  }

  let supported = false;
  try {
    supported = Boolean(await detector());
  } catch {
    supported = false;
  }

  if (supported) classList.remove(className);
  else classList.add(className);

  return { supported, applied: true };
}

export function selectImageSource({ webpSrc, jpgSrc, webpSupported = false } = {}) {
  if (webpSupported && isNonEmptySource(webpSrc)) {
    return { src: webpSrc, format: "webp", type: "image/webp" };
  }
  if (isNonEmptySource(jpgSrc)) {
    return { src: jpgSrc, format: "jpeg", type: "image/jpeg" };
  }
  return null;
}

export function selectPostImageSource({
  horizontalJpg,
  horizontalWebp,
  squareJpg,
  squareWebp,
  webpSupported = false,
  viewportWidth = Number.POSITIVE_INFINITY,
} = {}) {
  // The source contract requires a horizontal rendition for a post picture.
  if (!isNonEmptySource(horizontalJpg) && !isNonEmptySource(horizontalWebp)) return null;

  if (Number.isFinite(viewportWidth) && viewportWidth <= 460) {
    const square = selectImageSource({
      webpSrc: squareWebp,
      jpgSrc: squareJpg,
      webpSupported,
    });
    if (square) return { ...square, width: 640, height: 640 };
  }

  const horizontal = selectImageSource({
    webpSrc: horizontalWebp,
    jpgSrc: horizontalJpg,
    webpSupported,
  });
  return horizontal ? { ...horizontal, width: 640, height: 360 } : null;
}
