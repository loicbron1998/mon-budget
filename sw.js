// Mon Budget : fonctionne hors ligne. Les cours (API) passent toujours par le réseau.
// La page est toujours redemandée au serveur sans cache (no-store) : chaque nouvelle version publiée s'affiche au prochain lancement.
const CACHE='monbudget-v15';
const FILES=['./','index.html','manifest.webmanifest','icon-192.png','icon-512.png','apple-touch-icon.png',
  'https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'reload'})))));self.skipWaiting();});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=='GET'||/twelvedata|coingecko|frankfurter|eodhd/.test(u.hostname)) return;
  const own=u.origin===self.location.origin;
  // nos propres fichiers : réseau sans cache d'abord, copie locale seulement hors connexion
  const req=own?new Request(e.request,{cache:'no-store'}):e.request;
  e.respondWith(fetch(req).then(r=>{ if(r.ok){const cp=r.clone();caches.open(CACHE).then(c=>c.put(e.request,cp));} return r;}).catch(()=>caches.match(e.request,{ignoreSearch:true})));
});
