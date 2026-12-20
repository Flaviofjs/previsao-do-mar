/* Previsão do mar — service worker
   Regra principal: previsão e boletim são sempre da rede.
   O cache guarda só a casca do app (páginas, ícones, Leaflet)
   para abrir rápido e funcionar sem internet na tela da âncora. */
const CACHE = 'previsao-mar-v1';
const SHELL = [
  './',
  './index.html',
  './ancora.html',
  './manifest.webmanifest',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './leaflet/leaflet.css',
  './leaflet/leaflet.js',
  './leaflet/images/layers.png',
  './leaflet/images/layers-2x.png',
  './leaflet/images/marker-icon.png',
  './leaflet/images/marker-icon-2x.png',
  './leaflet/images/marker-shadow.png'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE)
      .then(cache => cache.addAll(SHELL))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  /* Outro domínio (Open-Meteo, mapa, fontes): sempre rede, sem cache.
     Previsão velha nunca é servida como se fosse nova. */
  if (url.origin !== self.location.origin) return;

  /* Boletim da Marinha: sempre rede, nunca cache. */
  if (url.pathname.endsWith('/boletim.json')) {
    event.respondWith(fetch(req, { cache: 'no-store' }));
    return;
  }

  /* Páginas: rede primeiro (pega a versão nova), cache só se estiver offline. */
  if (req.mode === 'navigate') {
    event.respondWith(
      fetch(req)
        .then(res => {
          const copy = res.clone();
          caches.open(CACHE).then(cache => cache.put(req, copy));
          return res;
        })
        .catch(() => caches.match(req, { ignoreSearch: true })
          .then(hit => hit || caches.match('./index.html')))
    );
    return;
  }

  /* Arquivos da casca (ícones, Leaflet, manifesto): cache primeiro,
     atualizando em segundo plano. */
  event.respondWith(
    caches.match(req, { ignoreSearch: true }).then(hit => {
      const network = fetch(req)
        .then(res => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(CACHE).then(cache => cache.put(req, copy));
          }
          return res;
        })
        .catch(() => hit);
      return hit || network;
    })
  );
});
