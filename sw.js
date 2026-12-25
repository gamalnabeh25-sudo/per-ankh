/* بر عنخ — service worker.
 *
 * The site publishes twice a day, so a cache that answers navigation from storage is a
 * cache that serves yesterday's correction: the whole point of the king pages is that a
 * source claim gets fixed and the reader sees the fix. So HTML is network-first and the
 * cache is only a fallback for being offline, never a shortcut for being fast.
 *
 * The assets are the other way round. Every one of them is requested with a changing name
 * (?v=2026...) or lives under /assets/, so a cached copy is a copy of the same bytes; those
 * are cache-first, and a new ?v= is a new cache entry by definition.
 *
 * Nothing cross-origin is cached: the Supabase session calls must never be answered from a
 * cache, and a stale answer there is a wrong answer about who is signed in.
 */
// The cache name carries the version, and the version changes when this file changes —
// not on every deploy. Content freshness is network-first's job, so a new cache is only
// needed when the precache list or a strategy changes; a new name on every publish would
// throw away a working cache twice a day for nothing.
var VERSION = 'v2';
var CACHE = 'pa-' + VERSION;
var OFFLINE = '/offline.html';
var PRECACHE = [
  OFFLINE,
  '/manifest.webmanifest',
  '/assets/pwa/icon-192.png',
  '/assets/pwa/icon-512.png',
  '/assets/fonts.css'
];
var NET_TIMEOUT = 5000;

self.addEventListener('install', function (e) {
  e.waitUntil(
    caches.open(CACHE)
      .then(function (c) { return c.addAll(PRECACHE); })
      .catch(function () { /* a missing precache entry must not block the install */ })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (e) {
  e.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (k) {
        if (k !== CACHE) return caches.delete(k);
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

function isVersionedAsset(url) {
  return url.searchParams.has('v') || url.pathname.indexOf('/assets/') === 0;
}

function networkFirst(request) {
  return new Promise(function (resolve) {
    var settled = false;
    var timer = setTimeout(function () {
      if (settled) return;
      settled = true;
      caches.match(request).then(function (hit) { resolve(hit || caches.match(OFFLINE)); });
    }, NET_TIMEOUT);

    fetch(request).then(function (res) {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      if (res && res.ok) {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(request, copy); });
      }
      resolve(res);
    }).catch(function () {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      caches.match(request).then(function (hit) {
        resolve(hit || caches.match(OFFLINE));
      });
    });
  });
}

function cacheFirst(request) {
  return caches.match(request).then(function (hit) {
    if (hit) {
      // refresh in the background so a republished asset with the same name is not stuck
      fetch(request).then(function (res) {
        if (res && res.ok) caches.open(CACHE).then(function (c) { c.put(request, res.clone()); });
      }).catch(function () {});
      return hit;
    }
    return fetch(request).then(function (res) {
      if (res && res.ok) {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(request, copy); });
      }
      return res;
    });
  });
}

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  if (req.mode === 'navigate' || req.destination === 'document') {
    e.respondWith(networkFirst(req));
    return;
  }
  if (isVersionedAsset(url)) {
    e.respondWith(cacheFirst(req));
    return;
  }
  e.respondWith(networkFirst(req));
});
