/* global self, caches, fetch */
const PREFIX = `ar-stretch:${new URL(self.registration.scope).pathname}:`;
const CACHE = `${PREFIX}v3`;
const FILES = [
  './', './index.html', './styles.css', './app.js', './pwa.js', './manifest.webmanifest',
  './assets/aframe-1.5.0.min.js', './assets/arjs-3.4.5.js',
  './assets/stretch-coach.glb', './assets/camera_para.dat', './assets/ar-stretch.patt', './assets/ar-stretch-card.png',
  './assets/icon-192.png', './assets/icon-512.png', './assets/icon-maskable-512.png',
  './assets/apple-touch-icon.png'
];
self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(keys
    .filter((key) => key.startsWith(PREFIX) && key !== CACHE).map((key) => caches.delete(key))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== self.location.origin ||
      !url.href.startsWith(self.registration.scope) || request.headers.has('range')) return;
  // Only cache shipped app resources, not arbitrary paths on this origin.
  const allowed = FILES.some((file) => new URL(file, self.registration.scope).pathname === url.pathname);
  if (!allowed) return;
  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const cached = await cache.match(request, { ignoreSearch: true });
    const network = async () => {
      const response = await fetch(request);
      if (response.ok) await cache.put(request, response.clone());
      if (!response.ok && cached) return cached;
      return response;
    };
    // Reuse the large model immediately, refreshing it for the next visit.
    if (cached && url.pathname.endsWith('.glb')) {
      event.waitUntil(network().catch(() => {}));
      return cached;
    }
    try { return await network(); }
    catch (error) {
      if (cached) return cached;
      if (request.mode === 'navigate') return await cache.match(new URL('./',self.registration.scope).href);
      throw error;
    }
  })());
});
