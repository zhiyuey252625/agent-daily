/* Cache the app shell; daily.json always goes to the network, never fake a fresh update. */
const CACHE = 'agent-daily-mobile-v1';
const SHELL = ['./','./index.html','./styles.css','./model.js','./app.js','./bootstrap.js','./manifest.webmanifest','./icon-192.png','./icon-512.png'];
self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k.startsWith('agent-daily-mobile-') && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if(event.request.method !== 'GET' || url.origin !== self.location.origin || url.pathname.endsWith('/daily.json')) return;
  const scope = new URL('./', self.location.href).pathname;
  if(!url.pathname.startsWith(scope)) return;
  event.respondWith(fetch(event.request).then(response => {
    if(response.ok){const copy=response.clone();event.waitUntil(caches.open(CACHE).then(c=>c.put(event.request,copy)));}
    return response;
  }).catch(async () => {
    const cached=await caches.match(event.request);
    if(cached) return cached;
    if(event.request.mode === 'navigate') return (await caches.match('./index.html')) || Response.error();
    return Response.error();
  }));
});
