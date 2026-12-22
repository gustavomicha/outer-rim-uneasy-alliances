// Service worker: keeps the whole app on the device so it works offline and can be installed.
// CACHE is stamped with a hash of the pages at build time, so a new build replaces the old copy.
const CACHE = "uneasy-alliances-068da64e2a47";
const PAGES = ["./index.html", "./v2.html", "./v3.html"];
const ASSETS = [...PAGES, "./manifest.webmanifest", "./icon-192.png", "./icon-512.png"];

self.addEventListener("install", e => {
  // "reload" skips the HTTP cache, which could still hold pages from the previous build
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS.map(a => new Request(a, { cache: "reload" })))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  if (req.mode === "navigate") {
    const file = new URL(req.url).pathname.split("/").pop();
    const page = PAGES.find(p => p === `./${file}`) || "./index.html";
    e.respondWith(caches.match(page).then(hit => hit || fetch(req)));
    return;
  }
  e.respondWith(
    caches.match(req).then(hit => hit || fetch(req).then(res => {
      if (res.ok && new URL(req.url).origin === location.origin) {
        const copy = res.clone();
        caches.open(CACHE).then(c => c.put(req, copy));
      }
      return res;
    }))
  );
});
