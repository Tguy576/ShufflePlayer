// Service worker: keeps a copy of the app itself on the phone so the
// home-screen icon opens even with no connection. (Songs are stored by the
// app in a separate "songs" cache; this file never touches them.)

// Change the name when the app is updated so old copies get cleared out.
const SHELL = 'shell-2026.12.27.5';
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

// Opening the app: the saved copy at once, and a fresh one from the PC fetched meanwhile for the next time. (Waiting for the PC
// first meant up to 3 seconds of white screen every time it couldn't be reached.) New versions still arrive: the app itself
// compares its version with the PC's and then updates, which throws the saved copy away and comes in through networkFirst.
function savedFirst(event, request) {
  event.respondWith(caches.open(SHELL).then(c => c.match(request)).then(saved => {
    if (!saved) return networkFirst(request);
    event.waitUntil(fetch(request, {cache: 'no-store'})
      .then(r => r.ok && caches.has(SHELL).then(is => is && caches.open(SHELL).then(c => c.put(request, r)))).catch(() => {}));
    return saved;
  }));
}

self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET' || url.origin !== location.origin) return;
  if (event.request.mode === 'navigate' && url.pathname === '/') {
    if (url.search) event.respondWith(networkFirst(new Request('/')));   // /?v=…: the app is updating itself
    else savedFirst(event, new Request('/'));
  } else if (SHELL_FILES.includes(url.pathname)) {
    if (url.search || event.request.cache === 'reload' || event.request.cache === 'no-store') event.respondWith(networkFirst(event.request));
    else savedFirst(event, event.request);
  }
  // Everything else (/api, /music) goes straight to the network.
});
