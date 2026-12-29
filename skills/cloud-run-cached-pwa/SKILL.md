---
name: cloud-run-cached-pwa
description: Transform Google Cloud Run backend web services into offline-first, instantly loading PWAs using Pure Cache-First Service Worker architecture with atomic version buckets and a 24-hour background revalidation gate. Use when building or optimizing web apps on Cloud Run to eliminate cold starts and guarantee sub-second loads.
---

# Cloud Run Cached PWA

Transform server-rendered or dynamic web applications deployed on **Google Cloud Run** into true offline-first, instantly loading Progressive Web Apps (PWAs).

Cloud Run containers scale to zero when idle, causing cold-start latency (1–3+ seconds) on initial requests. By pairing Cloud Run with a Service Worker running a **Pure Cache-First App Shell with Atomic Version Buckets**, a **24-Hour Background Revalidation Gate**, and **Timeout-Guarded Network-First API routing**, client browsers load instantly (< 1s / 0ms) from local cache without ever blocking on network conditions, while checking for new deployments non-disruptively in the background.

---

## 1. Core Architecture & Constraints

```
┌──────────────────────────────────────────────────────────────┐
│                        Client Browser                        │
│                                                              │
│  [Page Request] ───► [Service Worker]                        │
│                             │                                │
│           ┌─────────────────┴─────────────────┐              │
│           ▼                                   ▼              │
│   [App Shell / Assets]                [Dynamic APIs]         │
│   Pure Cache-First                    Network-First (4s TO)  │
│   • HTML Shell (/ , /app)             • /api/*               │
│   • Local CSS / JS / Favicon          • Fallback Cache       │
│   • CDN Fonts & Scripts               • 503 Offline JSON     │
│   • Atomic Bucket (app-shell-<hash>)                         │
│           │                                   │              │
└───────────┼───────────────────────────────────┼──────────────┘
            │ (background 24h update check)     │ (online / fallback)
            ▼                                   ▼
┌──────────────────────────────────────────────────────────────┐
│                   Google Cloud Run Service                   │
│                                                              │
│  • /sw.js  ──► Cache-Control: no-cache, max-age=0            │
│                Service-Worker-Allowed: /                     │
│                Embeds BUILD_HASH = '<git-sha>'               │
│  • CSP     ──► worker-src 'self'; connect-src ...            │
└──────────────────────────────────────────────────────────────┘
```

### 1.1 Serving `/sw.js` from the Backend

* **Scope Isolation Rule**: By default, a Service Worker's execution scope is restricted to its folder path (e.g. `/static/sw.js` can only control `/static/*`).
* **Root Scope Requirement**: To control the entire origin (`/`, `/app`, `/api/*`), `/sw.js` must be served at the root URL path or emit `Service-Worker-Allowed: /`.
* **Zero-Caching for `/sw.js`**: Cloud Run container deployments must be detected by the browser when revalidation runs. Never allow `/sw.js` to be cached by CDNs or browser disk cache.

#### Backend Implementation (Flask Example)
```python
from flask import send_from_directory, make_response

@app.route('/sw.js')
def service_worker():
    """Serve service worker at root scope with zero-cache headers."""
    response = make_response(
        send_from_directory(app.static_folder, 'sw.js', mimetype='application/javascript')
    )
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    response.headers['Service-Worker-Allowed'] = '/'
    return response
```

### 1.2 Content Security Policy (CSP) Directives

Ensure your application's security middleware allows the Service Worker and its caching network targets:

```python
csp = (
    "default-src 'self'; "
    "worker-src 'self'; "
    "script-src 'self' https://cdnjs.cloudflare.com; "
    "style-src 'self' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "connect-src 'self' https://fonts.googleapis.com https://fonts.gstatic.com https://cdnjs.cloudflare.com; "
    "img-src 'self' data: https:; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "frame-ancestors 'none';"
)
response.headers['Content-Security-Policy'] = csp
```

---

## 2. Pure Cache-First Strategy with Atomic Version Buckets

To guarantee deterministic < 1s loads and true offline-first performance, app shell assets are served **Pure Cache-First** from an atomic version bucket (`app-shell-${BUILD_HASH}`).

* **No synchronous network revalidation on navigation:** Fetch handlers never await the network if a cached asset exists. Flaky "lie-fi" connections cannot stall the UI.
* **Atomic Version Buckets:** Cache names incorporate the deployment hash (e.g., `app-shell-v20260828-1`). All assets for a version stay mutually compatible.
* **Zero Header Cloned Blobs:** Eliminates the complexity of modifying response headers at runtime.

### Service Worker Implementation (`static/sw.js`)

```javascript
// Injected at build / deployment time
const BUILD_HASH = 'v20260828.1';
const CACHE_NAME = `app-shell-${BUILD_HASH}`;
const API_FALLBACK_CACHE = 'api-fallback-v1';

// Critical App Shell assets to pre-cache
const PRECACHE_ASSETS = [
    '/',
    '/static/style.css',
    '/static/script.js',
    '/static/favicon.svg',
    'https://cdnjs.cloudflare.com/ajax/libs/dompurify/3.0.8/purify.min.js',
    'https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;700&display=swap'
];

/**
 * Pure Cache-First strategy: Return from cache immediately.
 * Only hit network on cache miss.
 */
async function handleCacheFirst(request) {
    const cache = await caches.open(CACHE_NAME);
    const cachedResponse = await cache.match(request);

    if (cachedResponse) {
        return cachedResponse;
    }

    // Cache Miss: Fetch from network and populate current version bucket
    try {
        const networkResponse = await fetch(request);
        if (networkResponse && networkResponse.status === 200) {
            await cache.put(request, networkResponse.clone());
        }
        return networkResponse;
    } catch (err) {
        console.error('[SW] Network fetch failed and asset not in cache:', request.url);
        throw err;
    }
}
```

---

## 3. Dynamic API Routing with Lie-Fi Timeout

Dynamic APIs (`/api/*`) use **Network-First** guarded by a strict 4-second timeout via `AbortController`. If the connection is stalled or offline, it falls back to cached API responses or returns an offline JSON response.

```javascript
const API_TIMEOUT_MS = 4000;

async function handleApiRequest(request) {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), API_TIMEOUT_MS);

    try {
        const networkResponse = await fetch(request, { signal: controller.signal });
        clearTimeout(timeoutId);

        if (networkResponse && networkResponse.ok) {
            const cache = await caches.open(API_FALLBACK_CACHE);
            cache.put(request, networkResponse.clone());
        }
        return networkResponse;
    } catch (error) {
        clearTimeout(timeoutId);
        console.warn('[SW] API network failure or timeout, falling back to cache:', request.url);

        const cache = await caches.open(API_FALLBACK_CACHE);
        const fallback = await cache.match(request);
        if (fallback) {
            return fallback;
        }

        // Return structured offline JSON response
        return new Response(
            JSON.stringify({ error: 'Offline or server timeout', offline: true }),
            { status: 503, headers: { 'Content-Type': 'application/json' } }
        );
    }
}
```

---

## 4. Lifecycle & Atomic Cache Invalidation

```javascript
// Install Event: Pre-cache new App Shell bucket
self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then(async (cache) => {
            for (const url of PRECACHE_ASSETS) {
                try {
                    const response = await fetch(url);
                    if (response.ok) {
                        await cache.put(url, response);
                    }
                } catch (e) {
                    console.warn('[SW] Pre-cache failed for:', url, e);
                }
            }
        })
    );
});

// Activate Event: Atomically purge older app-shell-* version buckets
self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys().then((keys) => {
            return Promise.all(
                keys.map((key) => {
                    // Delete old app shell buckets that do not match the current BUILD_HASH
                    if (key.startsWith('app-shell-') && key !== CACHE_NAME) {
                        console.log('[SW] Purging old cache bucket:', key);
                        return caches.delete(key);
                    }
                })
            );
        }).then(() => self.clients.claim())
    );
});

// Fetch Dispatcher
self.addEventListener('fetch', (event) => {
    const url = new URL(event.request.url);

    // API Routes -> Network-First with Timeout
    if (url.pathname.startsWith('/api/')) {
        event.respondWith(handleApiRequest(event.request));
        return;
    }

    // Static Assets & App Shell -> Pure Cache-First
    event.respondWith(handleCacheFirst(event.request));
});

// Message Listener for explicit cache control
self.addEventListener('message', (event) => {
    if (!event.data) return;

    switch (event.data.action) {
        case 'SKIP_WAITING':
            self.skipWaiting();
            break;
        case 'CLEAR_CACHES':
            event.waitUntil(
                caches.keys().then((keys) => Promise.all(keys.map((k) => caches.delete(k))))
            );
            break;
    }
});
```

---

## 5. Client-Side Registration & 24-Hour Revalidation Gate

Add this snippet to your main client script (e.g. `static/script.js`). It registers the Service Worker and runs a background `registration.update()` check **at most once every 24 hours**.

```javascript
const TWENTY_FOUR_HOURS_MS = 24 * 60 * 60 * 1000;
const LAST_CHECK_KEY = 'sw_last_revalidation_timestamp';

function triggerBackgroundRevalidation(registration) {
    const now = Date.now();
    const lastChecked = parseInt(localStorage.getItem(LAST_CHECK_KEY) || '0', 10);

    if (now - lastChecked > TWENTY_FOUR_HOURS_MS) {
        console.log('[SW] 24 hours elapsed. Running background revalidation check...');
        registration.update()
            .then(() => {
                localStorage.setItem(LAST_CHECK_KEY, now.toString());
            })
            .catch((err) => {
                console.warn('[SW] Background revalidation failed (possibly offline):', err);
            });
    }
}

if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/sw.js', { scope: '/' })
            .then((registration) => {
                // Check for updates non-blockingly every 24h
                triggerBackgroundRevalidation(registration);
            })
            .catch((err) => console.error('[SW] Registration failed:', err));
    });
}
```

---

## 6. Verification & Automated Tests

Always write unit/integration tests verifying:

1. **Route & Scope**: `GET /sw.js` returns HTTP 200 with `application/javascript` and `Service-Worker-Allowed: /`.
2. **Revalidation Headers**: `GET /sw.js` includes `Cache-Control: no-cache, no-store, must-revalidate, max-age=0`.
3. **CSP**: Content-Security-Policy header contains `worker-src 'self'`.

```python
def test_service_worker_route(client):
    res = client.get('/sw.js')
    assert res.status_code == 200
    assert res.content_type.startswith('application/javascript')
    assert res.headers.get('Service-Worker-Allowed') == '/'
    assert 'no-cache' in res.headers.get('Cache-Control')
    assert 'max-age=0' in res.headers.get('Cache-Control')

def test_csp_allows_service_worker(client):
    res = client.get('/')
    csp = res.headers.get('Content-Security-Policy')
    assert "worker-src 'self'" in csp
```
