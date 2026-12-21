export async function registerPwa(options = {}) {
  const nav = options.navigator || (typeof navigator !== "undefined" ? navigator : null);
  const doc = options.document || (typeof document !== "undefined" ? document : null);
  const win = options.window || (typeof window !== "undefined" ? window : null);

  if (!nav || !nav.serviceWorker || !doc) {
    return { status: "unsupported" };
  }

  const root = options.root || doc.querySelector("[data-app-root]") || doc.documentElement;
  const scriptUrl = options.scriptUrl || "/sw.js";
  const scope = options.scope || "/";
  const registration = await nav.serviceWorker.register(scriptUrl, { scope });

  const markUpdateReady = () => {
    if (root && root.getAttribute("data-update-available") !== "true") {
      root.setAttribute("data-update-available", "true");
      if (win && typeof win.CustomEvent === "function") {
        root.dispatchEvent(new win.CustomEvent("phdnews:pwa-update-ready", {
          detail: { registration }
        }));
      }
    }
    if (typeof options.onUpdateReady === "function") {
      options.onUpdateReady(registration);
    }
  };

  const observeInstallingWorker = () => {
    const worker = registration.installing;
    if (!worker) return;
    worker.addEventListener("statechange", () => {
      if (worker.state === "installed" && nav.serviceWorker.controller) {
        markUpdateReady();
      }
    });
  };

  registration.addEventListener("updatefound", observeInstallingWorker);
  if (registration.waiting && nav.serviceWorker.controller) {
    markUpdateReady();
  }

  try {
    await registration.update();
  } catch (error) {
    // Keep the installed worker when the browser is offline or the update check fails.
  }

  return { status: "registered", registration };
}

export function watchForUpdateAndReload(options = {}) {
  const win = options.window || (typeof window !== "undefined" ? window : null);
  const doc = options.document || (typeof document !== "undefined" ? document : null);
  if (!win || !doc) return () => {};

  const root = options.root || doc.querySelector("[data-app-root]") || doc.documentElement;
  const intervalMs = Number.isFinite(options.intervalMs) ? options.intervalMs : 1000;
  const timer = win.setInterval(() => {
    if (root && root.getAttribute("data-update-available") === "true") {
      win.clearInterval(timer);
      win.location.reload();
    }
  }, intervalMs);

  return () => win.clearInterval(timer);
}

export function sendPwaMessage(message, serviceWorkerContainer) {
  const container = serviceWorkerContainer ||
    (typeof navigator !== "undefined" ? navigator.serviceWorker : null);
  if (!container || !container.controller || !message || typeof message !== "object") {
    return false;
  }
  container.controller.postMessage(message);
  return true;
}
