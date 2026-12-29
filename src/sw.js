/* Service worker of the installed app. vite.config.js fills in the file lists and writes it to dist/sw.js.
   Every file in assets/ has a hash in its name, so a kept file never gets old. */
const CORE = __CORE__; // needed to start
const MAPS = __MAPS__; // fetched when opened, all of them once the app is installed
const CACHE = "oeffi-quiz";
const PAGE = "./";
const isAsset = (file) => file.startsWith("assets/");
async function keep(cache, file) {
  if (isAsset(file) && (await cache.match(file))) return;
  const answer = await fetch(file, { cache: isAsset(file) ? "default" : "reload" });
  if (!answer.ok) throw new Error(`${file}: ${answer.status}`);
  await cache.put(file, answer);
}
self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    await Promise.all(CORE.map((file) => keep(cache, file)));
    await keep(cache, PAGE); // last, so that the kept page always finds its files
    await self.skipWaiting();
  })());
});
self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    const current = new Set([PAGE, ...CORE, ...MAPS].map((file) => new URL(file, self.registration.scope).href));
    await Promise.all((await cache.keys()).filter(({ url }) => !current.has(url)).map((old) => cache.delete(old)));
    await self.clients.claim();
  })());
});
self.addEventListener("message", (event) => {
  if (event.data !== "fetch-all") return;
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    for (const file of MAPS) await keep(cache, file).catch(() => {});
  })());
});
/** The newest page if there is a connection, otherwise the kept one. */
async function page(request) {
  const kept = await caches.match(PAGE, { cacheName: CACHE });
  const fresh = fetch(request.url, { cache: "no-cache" }).then((answer) => {
    if (!answer.ok && kept) throw new Error(`${answer.status}`);
    return answer;
  });
  if (!kept) return fresh;
  const late = new Promise((resolve) => setTimeout(resolve, 3000, kept));
  return Promise.race([fresh.catch(() => kept), late]);
}
async function asset(request) {
  const cache = await caches.open(CACHE);
  const kept = await cache.match(request, { ignoreVary: true });
  if (kept) return kept;
  const answer = await fetch(request);
  if (answer.ok && isAsset(request.url.slice(self.registration.scope.length))) await cache.put(request, answer.clone());
  return answer;
}
self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET" || !request.url.startsWith(self.registration.scope)) return;
  if (request.mode === "navigate") event.respondWith(page(request));
  else if (request.cache !== "no-store") event.respondWith(asset(request));
});
