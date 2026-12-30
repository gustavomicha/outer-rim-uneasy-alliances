// Service worker: keeps the whole app on the device so it works offline and can be installed.
// CACHE is stamped with a hash of the pages at build time, so a new build replaces the old copy.
const CACHE = "uneasy-alliances-0180424fed61";
const ASSETS = ["./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png"];
// V2 is only stored once somebody opens it, in a cache of its own that outlives new builds
const V2 = "./v2.html";
const V2_CACHE = "uneasy-alliances-v2-page";

self.addEventListener("install", e => {
  // "reload" skips the HTTP cache, which could still hold pages from the previous build
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS.map(a => new Request(a, { cache: "reload" })))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil((async () => {
    // earlier builds stored V2 for everybody: whoever has it keeps it offline
    const v2 = await caches.match(V2);
    if (v2) await (await caches.open(V2_CACHE)).put(V2, v2);
    const keys = await caches.keys();
    await Promise.all(keys.filter(k => k !== CACHE && k !== V2_CACHE).map(k => caches.delete(k)));
    await self.clients.claim();
  })());
});

async function refreshV2() {
  const res = await fetch(V2, { cache: "no-cache" });
  if (res.ok) await (await caches.open(V2_CACHE)).put(V2, res.clone());
  return res;
}

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin === location.origin && url.pathname.endsWith("/v2.html")) {
    const fresh = refreshV2();
    e.waitUntil(fresh.catch(() => {}));
    e.respondWith(caches.match(V2).then(hit => hit || fresh));
    return;
  }
  // every other address, the old v3.html included, is the app itself
  if (req.mode === "navigate") {
    e.respondWith(caches.match("./index.html").then(hit => hit || fetch(req)));
    return;
  }
  e.respondWith(
    caches.match(req).then(hit => hit || fetch(req).then(res => {
      if (res.ok && url.origin === location.origin) {
        const copy = res.clone();
        caches.open(CACHE).then(c => c.put(req, copy));
      }
      return res;
    }))
  );
});
