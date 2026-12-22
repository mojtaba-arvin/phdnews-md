"use strict";

var CACHE_PREFIX = "phdnews-pwa";
var CACHE_VERSION = "v1";
var PRECACHE_CACHE = CACHE_PREFIX + "-precache-" + CACHE_VERSION;
var STATIC_CACHE = CACHE_PREFIX + "-static-" + CACHE_VERSION;
var DATA_CACHE = CACHE_PREFIX + "-data-" + CACHE_VERSION;
var MEDIA_CACHE = CACHE_PREFIX + "-media-" + CACHE_VERSION;
var APP_SHELL_URL = "/";
var OFFLINE_SHELL_URL = "/offline.html";
var MANIFEST_URL = "/manifest.webmanifest";
var DB_NAME = "phdnews-pwa-resources";
var DB_VERSION = 1;
var STORE_NAME = "path-resources";
var MESSAGE_APIS = Object.freeze([
  "setPathResources",
  "clearPathResources",
  "enableOfflineShell",
  "disableOfflineShell"
]);
var offlineShellEnabled = true;
var lastNavigationRequest = null;

function isSafeLocalPath(value) {
  if (typeof value !== "string" || value.charAt(0) !== "/") return false;
  try {
    return new URL(value, self.location.origin).origin === self.location.origin;
  } catch (error) {
    return false;
  }
}

var precacheUrls = [APP_SHELL_URL, OFFLINE_SHELL_URL, MANIFEST_URL];
if (Array.isArray(self.__PHDNEWS_PRECACHE_URLS)) {
  precacheUrls = precacheUrls.concat(self.__PHDNEWS_PRECACHE_URLS.filter(isSafeLocalPath));
}

function normalizePath(path) {
  if (typeof path !== "string" || path.length === 0) return null;
  try {
    var url = new URL(path, self.location.origin);
    if (url.origin !== self.location.origin) return null;
    return url.pathname;
  } catch (error) {
    return null;
  }
}

function normalizeResources(resources) {
  if (!Array.isArray(resources)) return null;
  var normalized = [];
  for (var index = 0; index < resources.length; index += 1) {
    if (typeof resources[index] !== "string") return null;
    try {
      var url = new URL(resources[index], self.location.origin);
      if (url.origin !== self.location.origin) return null;
      normalized.push(url.href);
    } catch (error) {
      return null;
    }
  }
  return normalized;
}

function openResourceDb() {
  return new Promise(function(resolve, reject) {
    var request = indexedDB.open(DB_NAME, DB_VERSION);
    request.onupgradeneeded = function() {
      var db = request.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME);
      }
    };
    request.onsuccess = function() {
      resolve(request.result);
    };
    request.onerror = function() {
      reject(request.error || new Error("Unable to open the PWA resource store."));
    };
  });
}

function setPathResources(path, resources) {
  var normalizedPath = normalizePath(path);
  var normalized = normalizeResources(resources);
  if (!normalizedPath || !normalized) {
    return Promise.reject(new Error("Path resources must be same-origin paths and an array of URLs."));
  }
  return openResourceDb().then(function(db) {
    return new Promise(function(resolve, reject) {
      var transaction = db.transaction(STORE_NAME, "readwrite");
      transaction.objectStore(STORE_NAME).put(normalized, normalizedPath);
      transaction.oncomplete = function() {
        db.close();
        resolve(true);
      };
      transaction.onerror = function() {
        db.close();
        reject(transaction.error || new Error("Unable to save path resources."));
      };
      transaction.onabort = function() {
        db.close();
        reject(transaction.error || new Error("Saving path resources was aborted."));
      };
    });
  });
}

function getPathResources(path) {
  var normalizedPath = normalizePath(path);
  if (!normalizedPath) return Promise.resolve(null);
  return openResourceDb().then(function(db) {
    return new Promise(function(resolve, reject) {
      var transaction = db.transaction(STORE_NAME, "readonly");
      var request = transaction.objectStore(STORE_NAME).get(normalizedPath);
      request.onsuccess = function() {
        resolve(Array.isArray(request.result) ? request.result : null);
      };
      request.onerror = function() {
        reject(request.error || new Error("Unable to read path resources."));
      };
      transaction.oncomplete = function() {
        db.close();
      };
      transaction.onerror = function() {
        db.close();
        reject(transaction.error || new Error("Reading path resources failed."));
      };
    });
  });
}

function clearPathResources() {
  return openResourceDb().then(function(db) {
    return new Promise(function(resolve, reject) {
      var transaction = db.transaction(STORE_NAME, "readwrite");
      transaction.objectStore(STORE_NAME).clear();
      transaction.oncomplete = function() {
        db.close();
        resolve(true);
      };
      transaction.onerror = function() {
        db.close();
        reject(transaction.error || new Error("Unable to clear path resources."));
      };
    });
  });
}

function handleMessage(event) {
  var data = event.data;
  if (!data || typeof data !== "object") return;
  var api = data.gatsbyApi || data.type;
  if (MESSAGE_APIS.indexOf(api) === -1) return;

  var task = Promise.resolve();
  if (api === "setPathResources") {
    task = setPathResources(data.path, data.resources);
  } else if (api === "clearPathResources") {
    task = clearPathResources();
  } else if (api === "enableOfflineShell") {
    offlineShellEnabled = true;
  } else if (api === "disableOfflineShell") {
    offlineShellEnabled = false;
  }

  if (typeof event.waitUntil === "function") {
    event.waitUntil(task.catch(function() {
      return false;
    }));
  }
}

self.addEventListener("message", handleMessage);

function isCached(resource) {
  return caches.match(resource).then(function(response) {
    return Boolean(response);
  });
}

function handleNavigation(request) {
  lastNavigationRequest = request.url;
  if (!offlineShellEnabled) return fetch(request);

  var pathname = new URL(request.url).pathname;
  return getPathResources(pathname).then(function(resources) {
    if (!Array.isArray(resources)) return fetch(request);
    return isCached(APP_SHELL_URL).then(function(appShellCached) {
      if (!appShellCached) return fetch(request);
      return resources.reduce(function(previous, resource) {
        return previous.then(function(allCached) {
          if (!allCached) return false;
          return isCached(resource);
        });
      }, Promise.resolve(true)).then(function(allResourcesCached) {
        if (!allResourcesCached) return fetch(request);
        return caches.match(OFFLINE_SHELL_URL).then(function(shell) {
          return shell || fetch(request);
        });
      });
    });
  }).catch(function() {
    return fetch(request);
  });
}

function handleApiRequest(request) {
  var url = new URL(request.url);
  var marker = "/.gatsby-plugin-offline:";
  var markerIndex = url.pathname.indexOf(marker);
  if (markerIndex === -1) {
    return Promise.resolve(new Response("Malformed PWA API path.", {status: 400}));
  }

  var suffix = url.pathname.slice(markerIndex + marker.length);
  var api = suffix;
  var redirect = false;
  if (suffix.indexOf("=") !== -1) {
    var params = new URLSearchParams(suffix);
    api = params.get("api");
    redirect = params.get("redirect") === "true";
  }

  if (api === "enableOfflineShell") {
    offlineShellEnabled = true;
  } else if (api === "disableOfflineShell") {
    offlineShellEnabled = false;
  } else if (api && MESSAGE_APIS.indexOf(api) !== -1) {
    return Promise.resolve(new Response("Use the service-worker message API for path resources.", {status: 400}));
  } else if (api) {
    return Promise.resolve(new Response("Unknown PWA API.", {status: 404}));
  }

  if (redirect && lastNavigationRequest) {
    var target = new URL(lastNavigationRequest, self.location.origin);
    if (target.origin === self.location.origin) {
      return Promise.resolve(Response.redirect(target.href, 302));
    }
  }
  return Promise.resolve(new Response(null, {status: 204}));
}

function isCacheFirstAsset(url) {
  return /\.(js|css)$/i.test(url.pathname) ||
    url.pathname.indexOf("/static/") !== -1 ||
    url.pathname.slice(-7) === "/static";
}

function isPageData(url) {
  return /\/(page-data|data)\/.*\.json$/i.test(url.pathname);
}

function isStaleAsset(url) {
  return /\.(png|jpe?g|webp|avif|svg|gif|tiff|woff2?|json|css|js)$/i.test(url.pathname);
}

function cacheFirst(request, cacheName) {
  return caches.open(cacheName).then(function(cache) {
    return cache.match(request).then(function(cached) {
      if (cached) return cached;
      return fetch(request).then(function(response) {
        if (response && response.ok) {
          return cache.put(request, response.clone()).then(function() {
            return response;
          }).catch(function() {
            return response;
          });
        }
        return response;
      });
    });
  });
}

function staleWhileRevalidate(request, cacheName, event) {
  var update = caches.open(cacheName).then(function(cache) {
    return fetch(request).then(function(response) {
      if (response && response.ok) {
        return cache.put(request, response.clone()).then(function() {
          return response;
        });
      }
      return response;
    });
  }).catch(function() {
    return null;
  });

  if (event && typeof event.waitUntil === "function") {
    event.waitUntil(update.then(function() {
      return undefined;
    }));
  }

  return caches.open(cacheName).then(function(cache) {
    return cache.match(request);
  }).then(function(cached) {
    return cached || update.then(function(response) {
      return response || new Response("Resource unavailable offline.", {status: 503});
    });
  });
}

self.addEventListener("install", function(event) {
  event.waitUntil(
    caches.open(PRECACHE_CACHE)
      .then(function(cache) {
        return cache.addAll(precacheUrls);
      })
      .then(function() {
        return self.skipWaiting();
      })
  );
});

self.addEventListener("activate", function(event) {
  var currentCaches = [PRECACHE_CACHE, STATIC_CACHE, DATA_CACHE, MEDIA_CACHE];
  event.waitUntil(
    caches.keys().then(function(keys) {
      return Promise.all(keys.map(function(key) {
        if (key.indexOf(CACHE_PREFIX + "-") === 0 && currentCaches.indexOf(key) === -1) {
          return caches.delete(key);
        }
        return Promise.resolve(false);
      }));
    }).then(function() {
      return self.clients.claim();
    })
  );
});

self.addEventListener("fetch", function(event) {
  var request = event.request;
  if (request.method !== "GET") return;

  var url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  if (url.pathname.indexOf("/.gatsby-plugin-offline:") !== -1) {
    event.respondWith(handleApiRequest(request));
    return;
  }
  if (request.mode === "navigate") {
    event.respondWith(handleNavigation(request));
    return;
  }
  if (isCacheFirstAsset(url)) {
    event.respondWith(cacheFirst(request, STATIC_CACHE));
    return;
  }
  if (isPageData(url)) {
    event.respondWith(staleWhileRevalidate(request, DATA_CACHE, event));
    return;
  }
  if (isStaleAsset(url)) {
    event.respondWith(staleWhileRevalidate(request, MEDIA_CACHE, event));
  }
});
