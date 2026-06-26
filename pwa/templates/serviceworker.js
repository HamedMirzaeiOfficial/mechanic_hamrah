// Base Service Worker implementation.  To use your own Service Worker, set the PWA_SERVICE_WORKER_PATH variable in settings.py

var staticCacheName = "django-pwa-v" + new Date().getTime();
var filesToCache = [
    '/offline/',
    '/static/css/django-pwa-app.css',
    '/static/images/icons/icon-72x72.png',
    '/static/images/icons/icon-96x96.png',
    '/static/images/icons/icon-128x128.png',
    '/static/images/icons/icon-144x144.png',
    '/static/images/icons/icon-152x152.png',
    '/static/images/icons/icon-192x192.png',
    '/static/images/icons/icon-384x384.png',
    '/static/images/icons/icon-512x512.png',
    '/static/images/icons/splash-640x1136.png',
    '/static/images/icons/splash-750x1334.png',
    '/static/images/icons/splash-1242x2208.png',
    '/static/images/icons/splash-1125x2436.png',
    '/static/images/icons/splash-828x1792.png',
    '/static/images/icons/splash-1242x2688.png',
    '/static/images/icons/splash-1536x2048.png',
    '/static/images/icons/splash-1668x2224.png',
    '/static/images/icons/splash-1668x2388.png',
    '/static/images/icons/splash-2048x2732.png'
];

// Cache on install
self.addEventListener("install", event => {
    this.skipWaiting();
    event.waitUntil(
        caches.open(staticCacheName)
            .then(cache => {
                return cache.addAll(filesToCache);
            })
    )
});

// Clear cache on activate
self.addEventListener('activate', event => {
    event.waitUntil(
        caches.keys().then(cacheNames => {
            return Promise.all(
                cacheNames
                    .filter(cacheName => (cacheName.startsWith("django-pwa-")))
                    .filter(cacheName => (cacheName !== staticCacheName))
                    .map(cacheName => caches.delete(cacheName))
            );
        })
    );
});

// Serve from Cache
self.addEventListener("fetch", event => {
    var req = event.request;
    if (req.mode === "navigate") {
        event.respondWith(
            fetch(req).catch(function () {
                try {
                    var pageUrl = new URL(req.url);
                    var path = pageUrl.pathname.replace(/\/$/, "") || "/";
                    if (path === "/offline") {
                        return caches.match("/offline/");
                    }
                    var origin = (self.location && self.location.origin) || pageUrl.origin;
                    var offlineRedirect = new URL("/offline/", origin);
                    offlineRedirect.searchParams.set("return", req.url);
                    return Response.redirect(offlineRedirect.href, 302);
                } catch (e) {
                    return caches.match("/offline/");
                }
            })
        );
        return;
    }
    event.respondWith(
        caches.match(req)
            .then(function (response) {
                return response || fetch(req);
            })
            .catch(function () {
                return caches.match("/offline/");
            })
    );
});
