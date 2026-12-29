# Atomic Cache Buckets with 24-Hour Revalidation Gate

We are replacing per-asset header timestamping (7-day TTL) and synchronous cache revalidation with pure cache-first atomic version buckets and a 24-hour background revalidation gate. Synchronous revalidation on navigation caused 10+ second stalls on degraded networks ("lie-fi"), violating offline-first guarantees (<1s loads). Storing immutable app shell assets in versioned buckets (`app-shell-${BUILD_HASH}`) and throttling `registration.update()` checks to once per 24 hours delivers instant offline loading, eliminates Cloud Run CPU cold starts on repeat visits, and updates seamlessly in the background.

## Considered Options

- **Per-asset TTL with header timestamping (previous)**: Required response header cloning and caused blocking network calls during navigation when assets expired.
- **Stale-While-Revalidate on every request**: Triggered redundant Cloud Run requests on every navigation, defeating container cold-start savings.
- **Atomic version buckets with 24h background revalidation gate (chosen)**: Guaranteed sub-second load from cache with periodic, non-disruptive background updates.
