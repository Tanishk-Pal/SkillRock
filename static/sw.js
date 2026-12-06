/**
 * SkillRock Progressive Web App (PWA) Service Worker
 * Provides offline caching, lightning-fast static asset delivery, and installability.
 */

const CACHE_NAME = "skillrock-v1.4.1";

const PRECACHE_ASSETS = [
  "/",
  "/static/css/style.css",
  "/static/css/mobile.css",
  "/static/img/logo.jpg",
  "/static/img/icon-192.png",
  "/static/img/icon-512.png",
  "/static/img/apple-touch-icon.png",
  "/static/manifest.json"
];

// 1. Install Event — Pre-cache core app shell
self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.addAll(PRECACHE_ASSETS).catch((err) => {
        console.warn("[SkillRock SW] Pre-cache partial warning:", err);
      });
    }).then(() => self.skipWaiting())
  );
});

// 2. Activate Event — Clean up outdated caches
self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((cacheNames) => {
      return Promise.all(
        cacheNames.map((cacheName) => {
          if (cacheName !== CACHE_NAME) {
            return caches.delete(cacheName);
          }
        })
      );
    }).then(() => self.clients.claim())
  );
});

// 3. Fetch Event — Stale-While-Revalidate for static assets, Network-First for HTML
self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);

  // Skip non-GET requests, chrome extensions, analytics, or external origins
  if (request.method !== "GET" || !url.protocol.startsWith("http")) {
    return;
  }

  // Never cache sensitive authenticated API endpoints or admin routes
  if (
    url.pathname.startsWith("/admin") ||
    url.pathname.startsWith("/auth") ||
    url.pathname.startsWith("/signin") ||
    url.pathname.startsWith("/logout") ||
    url.pathname.startsWith("/api") ||
    url.pathname.startsWith("/healthz")
  ) {
    return;
  }

  // A1. Code Assets (JS & CSS) — Network-First with cache fallback so bugfixes deploy immediately
  if (url.pathname.endsWith(".js") || url.pathname.endsWith(".css")) {
    event.respondWith(
      fetch(request).then((networkResponse) => {
        if (networkResponse && networkResponse.status === 200) {
          const responseClone = networkResponse.clone();
          caches.open(CACHE_NAME).then((cache) => {
            cache.put(request, responseClone);
          });
        }
        return networkResponse;
      }).catch(() => caches.match(request))
    );
    return;
  }

  // A2. Static Media/Manifest Assets (Images, Fonts, JSON) — Cache-First with Background Revalidation
  if (url.pathname.startsWith("/static/") || url.pathname.endsWith(".png") || url.pathname.endsWith(".jpg") || url.pathname.endsWith(".webp") || url.pathname.endsWith(".svg")) {
    event.respondWith(
      caches.match(request).then((cachedResponse) => {
        const fetchPromise = fetch(request).then((networkResponse) => {
          if (networkResponse && networkResponse.status === 200) {
            const responseClone = networkResponse.clone();
            caches.open(CACHE_NAME).then((cache) => {
              cache.put(request, responseClone);
            });
          }
          return networkResponse;
        }).catch(() => cachedResponse);

        return cachedResponse || fetchPromise;
      })
    );
    return;
  }

  // B. HTML Pages / Navigations — Native fast network pass-through with offline cache fallback
  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).catch(() => {
        return caches.match(request).then((cachedResponse) => {
          return cachedResponse || caches.match("/");
        });
      })
    );
    return;
  }
});
