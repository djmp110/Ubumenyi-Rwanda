{% autoescape off %}/* Offline support. Only the files below and chapters the learner saves are kept.
   Pages with personal information are never stored on the device. */
var SHELL = "ubumenyi-shell-v3";
var SAVED = "ubumenyi-saved";
var FILES = ["/offline/"{% for url in shell %}, "{{ url|escapejs }}"{% endfor %}];

self.addEventListener("install", function (event) {
  event.waitUntil(caches.open(SHELL).then(function (cache) { return cache.addAll(FILES); })
    .then(function () { return self.skipWaiting(); }));
});

self.addEventListener("activate", function (event) {
  event.waitUntil(caches.keys().then(function (names) {
    return Promise.all(names.filter(function (name) { return name !== SHELL && name !== SAVED; })
      .map(function (name) { return caches.delete(name); }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener("fetch", function (event) {
  var request = event.request;
  var url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== location.origin) return;

  if (request.mode === "navigate") {
    // Always the internet first. Without it: the saved chapter, or the offline page.
    event.respondWith(fetch(request).catch(function () {
      return caches.match(url.pathname, { cacheName: SAVED }).then(function (saved) {
        return saved || caches.match("/offline/");
      });
    }));
    return;
  }
  event.respondWith(fetch(request).catch(function () { return caches.match(request); }));
});
{% endautoescape %}
