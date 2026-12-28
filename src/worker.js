// Keep older content hashes: a tab running the previous bundle may still
// need them. The page trims scene data on quota pressure, never at activation.
const bucket = 'west-lake-resources'
self.addEventListener('install', event => event.waitUntil(self.skipWaiting()))
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()))
self.addEventListener('fetch', event => {
  const request = event.request
  const url = new URL(request.url)
  // The streaming reader validates and stores its own bodies. Never tee them
  // here or serve a complete cached response to a Range request.
  if (request.method !== 'GET' || url.origin !== location.origin || request.headers.has('X-Lake-Asset') || request.headers.has('Range')) return
  const page = request.mode === 'navigate' && url.pathname === '/'
  // Older tabs can still request hashed scene files directly. Keep those
  // cacheable without shipping thousands of scene URLs with the map.
  const current = assets.has(url.pathname + url.search) ||
    (!url.search && /^\/(?:views|visitors|mips|lod|ktx)\/[a-f0-9]{20}\.[a-z0-9]+$/.test(url.pathname))
  if (!page && !current && !url.pathname.startsWith('/assets/') && !url.searchParams.has('v')) return
  let stored
  const result = (async () => {
    let cache
    try {
      cache = await caches.open(bucket)
      if (!page) {
        const hit = await cache.match(request)
        if (hit) return hit
      }
    } catch {
      // Storage is optional, including when permissions change mid-session.
      cache = null
    }
    let response
    try {
      response = await fetch(request)
    } catch (error) {
      if (page && cache) return await cache.match('/') || Response.error()
      throw error
    }
    if (cache && (page || current) && response.status === 200 && !response.redirected) {
      stored = cache.put(page ? '/' : request, response.clone()).catch(() => {})
    }
    return response
  })()
  event.waitUntil(result.then(() => stored, () => {}))
  event.respondWith(result)
})
