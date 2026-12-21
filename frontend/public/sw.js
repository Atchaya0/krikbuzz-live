const CACHE = 'krikbuzz-shell-v2';
const SHELL = ['/', '/manifest.webmanifest', '/icon-192.png', '/icon-512.png'];

async function storeShell(cache, response) {
  const html = await response.clone().text();
  const assets = [...html.matchAll(/(?:src|href)="(\/assets\/[^"]+)"/g)].map(match => match[1]);
  const missing = [];
  for (const path of assets)
    if (!await cache.match(path, {ignoreVary: true})) missing.push(path);
  if (missing.length) await cache.addAll(missing);
  await cache.put('/', response);
  for (const request of await cache.keys()) {
    const path = new URL(request.url).pathname;
    if (path.startsWith('/assets/') && !assets.includes(path)) await cache.delete(request);
  }
}

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    await cache.addAll(SHELL);
    await storeShell(cache, await cache.match('/'));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    for (const name of await caches.keys())
      if (name.startsWith('krikbuzz-shell-') && name !== CACHE) await caches.delete(name);
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== self.location.origin || url.pathname.startsWith('/api/') || url.pathname === '/api' || url.pathname === '/ws' || url.pathname.startsWith('/docs') || url.pathname === '/openapi.json') return;
  if (request.mode === 'navigate') {
    event.respondWith((async () => {
      try {
        const response = await fetch(request);
        if (response.ok && response.headers.get('content-type')?.includes('text/html')) {
          const cache = await caches.open(CACHE);
          // Store the new version only when all of its static assets are cached.
          await storeShell(cache, response.clone()).catch(()=>{});
        }
        return response;
      } catch {
        return await caches.match('/') || Response.error();
      }
    })());
    return;
  }
  if (url.pathname.startsWith('/assets/') || SHELL.includes(url.pathname)) {
    event.respondWith((async () => {
      // Vite serves same-origin hashed static assets with Vary: Origin.
      // The install fetch and module-script fetch have different Origin headers.
      const cached = await caches.match(request, {ignoreVary: true});
      if (cached) return cached;
      const response = await fetch(request);
      if (response.ok) await (await caches.open(CACHE)).put(request,response.clone());
      return response;
    })());
  }
});


let notificationQueue = Promise.resolve();
self.addEventListener('push', event => {
  if (!event.data) return;
  const data = event.data.json();
  if (typeof data.title !== 'string' || typeof data.body !== 'string' || !/^wicket-\d+$/.test(data.tag)) return;
  notificationQueue = notificationQueue.catch(()=>{}).then(async()=>{
    const cache = await caches.open('krikbuzz-push-seen-v1');
    const key = new Request(new URL('/.push-seen/'+data.tag, self.location.origin));
    if (await cache.match(key)) return;
    await self.registration.showNotification(data.title, {
      body: data.body, tag: data.tag, icon: '/icon-192.png', badge: '/icon-192.png'
    });
    await cache.put(key, new Response('shown'));
    const keys = await cache.keys();
    for (const old of keys.slice(0,Math.max(0,keys.length-128))) await cache.delete(old);
  });
  event.waitUntil(notificationQueue);
});

self.addEventListener('notificationclick', event => {
  event.notification.close();
  event.waitUntil((async () => {
    const windows = await self.clients.matchAll({type: 'window', includeUncontrolled: true});
    if (windows.length) return windows[0].focus();
    return self.clients.openWindow('/');
  })());
});
