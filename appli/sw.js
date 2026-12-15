// Service worker : fonctionnement hors-ligne + réception des notifications
const V = 'veille-v13';
const COQUILLE = ['./', 'index.html', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-180.png',
  'data/zone.json', 'data/communes.json', 'data/commerces.json',
  'https://unpkg.com/maplibre-gl@5.24.2/dist/maplibre-gl.css', 'https://unpkg.com/maplibre-gl@5.24.2/dist/maplibre-gl.js'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(V).then(c => c.addAll(COQUILLE)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

// Page et données de l'appli : réseau d'abord (toujours à jour), cache en secours hors-ligne.
// Bibliothèques externes (Leaflet) : cache d'abord.
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET') return;
  const frais = u.origin === self.location.origin;
  const tuile = /arcgisonline\.com|openfreemap\.org/.test(u.host);
  if (tuile) return; // les fonds de carte passent directement
  if (frais) {
    // cache: 'no-cache' : on redemande toujours au serveur, sinon le navigateur peut resservir une vieille page pendant 10 min
    e.respondWith(fetch(u.href, { cache: 'no-cache' }).then(r => { const c = r.clone(); caches.open(V).then(x => x.put(e.request, c)); return r; }).catch(() => caches.match(e.request)));
  } else {
    e.respondWith(caches.match(e.request).then(r => r || fetch(e.request).then(n => { const c = n.clone(); caches.open(V).then(x => x.put(e.request, c)); return n; })));
  }
});

// Notification envoyée par les agents : { title, body, id }
self.addEventListener('push', e => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (_) { d = { title: 'Veille Zone', body: e.data ? e.data.text() : '' }; }
  e.waitUntil(Promise.all([
    self.registration.showNotification(d.title || 'Nouvelle alerte', {
      body: d.body || '', icon: 'icons/icon-192.png', badge: 'icons/icon-192.png', tag: d.id || undefined, data: { id: d.id }
    }),
    self.navigator && self.navigator.setAppBadge ? self.navigator.setAppBadge().catch(() => {}) : null
  ]));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({ type: 'window' }).then(ws => {
    for (const w of ws) { if ('focus' in w) return w.focus(); }
    return self.clients.openWindow('./');
  }));
});
