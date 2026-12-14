// Minimal service worker: the app always opens in its latest version, and the
// saved copy is only used when the server can't be reached. API calls are never
// intercepted, so data is never served stale.
const CACHE = "uplift-shell-v4";
const TIMEOUT_MS = 4000;

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) =>
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  ),
);

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.origin !== self.location.origin || url.pathname.startsWith("/api/")) return;

  const saved = caches.open(CACHE).then((cache) => cache.match(event.request));
  const download = () => {
    const network = fetch(event.request);
    // Keep the worker alive until the copy is written, even if the app is closed.
    event.waitUntil(
      network
        .then(async (res) => {
          if (res.status !== 200) return;
          const copy = res.clone();
          const cache = await caches.open(CACHE);
          await cache.put(event.request, copy);
        })
        .catch(() => undefined),
    );
    return network;
  };

  // Files in /assets/ have a hash in their name, so a saved one is never outdated.
  if (url.pathname.startsWith("/assets/")) {
    event.respondWith(saved.then((res) => res || download()));
    return;
  }

  // The page itself: the server first, the saved copy if it is down or too slow.
  const network = download();
  const slow = new Promise((resolve) => setTimeout(resolve, TIMEOUT_MS));
  event.respondWith(
    Promise.race([network, slow.then(() => saved)])
      .catch(() => saved)
      .then((res) => res || network),
  );
});
