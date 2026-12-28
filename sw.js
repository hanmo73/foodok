/* FoodOK offline copy. The network always comes first; the saved copy is used only when there is no connection. */
var CACHE = "foodok-v1";
var KEEP = ["/", "/privacy/", "/manifest.webmanifest", "/icons/icon.svg", "/icons/icon-192.png"];
self.addEventListener("install", function(e){
  e.waitUntil(caches.open(CACHE).then(function(c){ return c.addAll(KEEP); }).then(function(){ return self.skipWaiting(); }));
});
self.addEventListener("activate", function(e){
  e.waitUntil(caches.keys().then(function(ks){
    return Promise.all(ks.filter(function(k){ return k.indexOf("foodok-")===0 && k!==CACHE; }).map(function(k){ return caches.delete(k); }));
  }).then(function(){ return self.clients.claim(); }));
});
self.addEventListener("fetch", function(e){
  var r = e.request, u = new URL(r.url);
  if(r.method!=="GET" || u.origin!==self.location.origin) return;
  var page = r.mode==="navigate";
  if(!page && KEEP.indexOf(u.pathname)<0 && !/^\/[a-z]+\.json$/.test(u.pathname)) return;
  e.respondWith(fetch(r).then(function(res){
    if(res.ok && res.type==="basic" && !res.redirected && (!page || KEEP.indexOf(u.pathname)>-1)){
      var copy = res.clone();
      e.waitUntil(caches.open(CACHE).then(function(c){ return c.put(u.pathname, copy); }).catch(function(){}));
    }
    return res;
  }).catch(function(err){
    return caches.match(u.pathname).then(function(hit){
      return hit || (page ? caches.match("/") : null) || Promise.reject(err);
    }).then(function(hit){ if(!hit) throw err; return hit; });
  }));
});
