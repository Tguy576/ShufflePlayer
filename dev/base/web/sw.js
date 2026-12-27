// Service worker: keeps a copy of the app itself on the phone so the
// home-screen icon opens even with no connection. (Songs are stored by the
// app in a separate "songs" cache; this file never touches them.)

// Change the name when the app is updated so old copies get cleared out.
const SHELL = 'shell-2026.12.24.2';
const SHELL_FILES = ['/', '/manifest.json', '/icon.png'];

self.addEventListener('install', event => {
  // {cache: 'reload'} = always get fresh files from the PC, never an old saved copy
  event.waitUntil(caches.open(SHELL).then(c => c.addAll(SHELL_FILES.map(u => new Request(u, {cache: 'reload'})))).then(() => self.skipWaiting()));
});

self.addEventListener('activate', event => {
  event.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith('shell-') && k !== SHELL).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// Try the PC first (so app updates arrive), but give up after 3 seconds
// and use the saved copy, so it still opens when you're offline.
function networkFirst(request) {
  return new Promise(resolve => {
    let done = false;
    const fallback = () => caches.match(request, {ignoreSearch: true}).then(r => {
      if (!done && r) { done = true; resolve(r); }
      return r;
    });
    const timer = setTimeout(fallback, 3000);
    fetch(request, {cache: 'no-store'}).then(resp => {
      clearTimeout(timer);
      if (resp.ok) {
        const copy = resp.clone();
        caches.open(SHELL).then(c => c.put(request, copy));
      }
      if (!done) { done = true; resolve(resp); }
    }).catch(() => {
      clearTimeout(timer);
      fallback().then(r => {
        if (!done) { done = true; resolve(r || new Response('Offline', {status: 503})); }
      });
    });
  });
}

self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET' || url.origin !== location.origin) return;
  if (event.request.mode === 'navigate' && url.pathname === '/') {
    event.respondWith(networkFirst(new Request('/')));
  } else if (SHELL_FILES.includes(url.pathname)) {
    event.respondWith(networkFirst(event.request));
  }
  // Everything else (/api, /music) goes straight to the network.
});
