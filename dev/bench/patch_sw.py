import os; DEV=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); APP=os.path.dirname(DEV)
src=DEV+'/base/web/sw.js'; dst=APP+'/web/sw.js'
s=open(src,encoding='utf-8',newline='').read(); CR='\r\n' in s; s=s.replace('\r\n','\n')
def R(a,b):
    global s; assert s.count(a)==1,(s.count(a),a[:80]); s=s.replace(a,b)
R("shell-2026.12.24.2","shell-2026.12.27.2")
R("self.addEventListener('fetch', event => {","""// Opening the app: the saved copy at once, and a fresh one from the PC fetched meanwhile for the next time. (Waiting for the PC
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

self.addEventListener('fetch', event => {""")
R("""    event.respondWith(networkFirst(new Request('/')));
  } else if (SHELL_FILES.includes(url.pathname)) {
    event.respondWith(networkFirst(event.request));""","""    if (url.search) event.respondWith(networkFirst(new Request('/')));   // /?v=…: the app is updating itself
    else savedFirst(event, new Request('/'));
  } else if (SHELL_FILES.includes(url.pathname)) {
    if (url.search || event.request.cache === 'reload' || event.request.cache === 'no-store') event.respondWith(networkFirst(event.request));
    else savedFirst(event, event.request);""")
open(dst,'w',encoding='utf-8',newline='').write(s.replace('\n','\r\n') if CR else s); print('sw ok')
