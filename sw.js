/* Dal seme alle stelle: service worker. Dall'1/12/2026 il gioco è quello in v2/ e questo file prende il posto di quello del gioco di prima.
   - All'attivazione cancella le cache vecchie (anche "seme-stelle-v4", con il gioco di prima).
   - Pagine e file senza versione: prima la rete; la copia salvata serve solo quando si è offline.
   - File con ?v=versione (disegni, suoni, cataloghi), font e libreria di accesso: prima la copia salvata; a parità di versione non
     cambiano mai. Quando arriva una versione nuova di un file, le copie vecchie dello stesso file si tolgono.
   - version.json, Firebase e ogni altro indirizzo passano sempre dalla rete. */
const CACHE = 'seme-stelle-v2a';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  const same = url.origin === self.location.origin;
  const font = url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com';
  const sdk = url.hostname === 'www.gstatic.com' && url.pathname.startsWith('/firebasejs/');
  if (!same && !font && !sdk) return;
  if (same && url.pathname.endsWith('/version.json')) return;
  const ok = res => res && (res.ok || res.type === 'opaque');
  if (font || sdk || (same && url.searchParams.has('v'))) {            /* non cambiano: prima la copia salvata */
    e.respondWith(caches.match(req).then(r => r || fetch(req).then(res => {
      if (ok(res)) { const cp = res.clone(); caches.open(CACHE).then(c => c.put(req, cp).then(() => same ? c.keys(req, { ignoreSearch: true }) : [])
        .then(ks => Promise.all(ks.filter(k => k.url !== req.url).map(k => c.delete(k))))).catch(() => {}); }
      return res;
    })));
    return;
  }
  const nav = req.mode === 'navigate';                                 /* il resto: prima la rete, la copia salvata se si è offline */
  e.respondWith(fetch(req).then(res => { if (ok(res)) { const cp = res.clone(); caches.open(CACHE).then(c => c.put(req, cp)).catch(() => {}); } return res; })
    .catch(() => caches.match(req, { ignoreSearch: nav }).then(r => r || (nav ? caches.match(new URL('v2/', self.registration.scope).href, { ignoreSearch: true }) : undefined))
      .then(r => r || Response.error())));
});
