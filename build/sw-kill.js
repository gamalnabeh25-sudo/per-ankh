/* بر عنخ — kill switch.
 *
 * If the service worker ever misbehaves on the live site, this file is the whole repair:
 * copy it over /sw.js and deploy. On the next page load every visitor's worker deletes its
 * caches and becomes inert — it stays registered, but it intercepts nothing, so every
 * request goes to the network and the site behaves as it did before the worker existed.
 *
 * It does not unregister itself on purpose. pa-account.js registers /sw.js on every page,
 * so an unregistering kill switch would be re-registered by the next page load and would
 * clear the caches again on every visit — a loop instead of a repair. An inert worker is
 * the stable state: one file, one deploy, no cache, no interception.
 *
 *   cp build/sw-kill.js sw.js && git commit && deploy
 */
self.addEventListener('install', function (e) {
  e.waitUntil(self.skipWaiting());
});

self.addEventListener('activate', function (e) {
  e.waitUntil(
    caches.keys()
      .then(function (keys) {
        return Promise.all(keys.map(function (k) { return caches.delete(k); }));
      })
      .then(function () { return self.clients.claim(); })
  );
});

// No fetch handler: without one the worker cannot answer a request, so every request goes
// to the network exactly as if no worker were registered.
