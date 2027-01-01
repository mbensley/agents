# Cached PWA

Domain vocabulary for offline-capable, instantly loading web applications deployed on Cloud Run using Service Workers.

## Language

**App Shell**:
The minimal static assets (HTML, CSS, JS, fonts, icons) required to render the application UI offline without backend server roundtrips.
_Avoid_: Base bundle, frontend skeleton, static bundle

**Build Hash**:
A unique digest or build identifier embedded directly into the Service Worker representing an immutable deployment generation.
_Avoid_: Version tag, commit ID, deployment stamp

**Version Bucket**:
An isolated Cache Storage namespace (`app-shell-${BUILD_HASH}`) tied to a specific build hash that is populated during install and deleted during activation of subsequent versions.
_Avoid_: Cache folder, asset pool, cache group

**Revalidation Gate**:
A client-side elapsed-time check that gates background `registration.update()` calls so the browser checks the server for new Service Worker versions at most once every 24 hours.
_Avoid_: Cache expiration, poll interval, TTL check

**Lie-Fi**:
A degraded connectivity condition where a client is technically connected to a network but requests hang without failing, requiring synthetic timeouts on dynamic requests.
_Avoid_: Weak network, slow connection, offline mode
