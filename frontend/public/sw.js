/*
 * Uygulama kabuğu (ADR-019, S21): telefon çevrimdışıyken sayfa yeniden
 * açılabilsin diye yalnız veri içermeyen kabuk önbelleğe alınır: sayfa
 * gezinmesinin HTML'i ve /assets dosyaları. API yanıtları önbelleğe alınmaz;
 * işin son görülen kopyası uygulamanın IndexedDB önbelleğindedir.
 */
const CACHE = "servisflow-shell-v1";

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(CACHE)
      .then((cache) => cache.add("/"))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys.filter((key) => key !== CACHE).map((key) => caches.delete(key)),
        ),
      )
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  const url = new URL(request.url);
  const shell =
    request.method === "GET" &&
    url.origin === self.location.origin &&
    (request.mode === "navigate" || url.pathname.startsWith("/assets/"));
  if (!shell) return;
  event.respondWith(
    fetch(request)
      .then((response) => {
        if (response.ok) {
          const copy = response.clone();
          const key = request.mode === "navigate" ? "/" : request;
          void caches.open(CACHE).then((cache) => cache.put(key, copy));
        }
        return response;
      })
      .catch(async () => {
        const cached = await caches.match(
          request.mode === "navigate" ? "/" : request,
        );
        return cached ?? Response.error();
      }),
  );
});
