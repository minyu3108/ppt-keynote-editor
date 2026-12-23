// 離線快取：有網路時先拿最新版，沒網路就用存起來的
const CACHE = "pptnotes-v2";
const FILES = ["./", "./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png", "./icon-maskable-512.png", "./apple-touch-icon.png"];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  // caches 是整個網域共用的，只刪自己的舊版，不要動到其他工具的快取
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("pptnotes-v") && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request;
  // 從檔案 App 的「分享」選這個工具：把檔案先存起來，再導回首頁讓頁面去讀
  if (req.method === "POST" && new URL(req.url).pathname.endsWith("/share-target")) {
    e.respondWith((async () => {
      try {
        const fd = await req.formData();
        const files = fd.getAll("pptx").filter(f => f && f.name && /\.pptx$/i.test(f.name));
        const c = await caches.open("share");
        for (const k of await c.keys()) await c.delete(k);
        let i = 0;
        for (const f of files) await c.put("./shared-" + (i++), new Response(f, { headers: { "x-name": encodeURIComponent(f.name) } }));
        return Response.redirect(new URL("./?shared=" + files.length, self.registration.scope).href, 303);
      } catch (err) {
        return Response.redirect(new URL("./?shared=0", self.registration.scope).href, 303);
      }
    })());
    return;
  }
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;
  e.respondWith(
    fetch(req).then(res => {
      if (res && res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }
      return res;
    }).catch(() => caches.match(req, { ignoreSearch: true }).then(r => r || caches.match("./index.html")))
  );
});
