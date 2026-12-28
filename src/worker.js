// Reuse content-addressed resources across releases. Never prefetch unvisited scenes.
const bucket = 'west-lake-resources'
self.addEventListener('install', event => event.waitUntil(self.skipWaiting()))
self.addEventListener('activate', event => event.waitUntil((async () => {
  const cache = await caches.open(bucket)
  for (const request of await cache.keys()) {
    const {pathname,search} = new URL(request.url)
    if (pathname !== '/' && !assets.has(pathname+search)) await cache.delete(request)
  }
  await self.clients.claim()
})()))
self.addEventListener('fetch', event => {
  const request = event.request
  const url = new URL(request.url)
  if (request.method !== 'GET' || url.origin !== location.origin || request.headers.has('X-Lake-Asset')) return
  const page = request.mode === 'navigate' && url.pathname === '/'
  if (!page && !assets.has(url.pathname + url.search)) return
  let stored
  const result = (async()=>{
    const cache = await caches.open(bucket)
    if (!page) {
      const hit = await cache.match(request)
      if (hit) return hit
    }
    let response
    try { response = await fetch(request) } catch (error) {
      if (page) return await cache.match('/') || Response.error()
      throw error
    }
    if (response.ok && !response.redirected && response.status === 200) {
      const copy=response.clone()
      stored=cache.put(page ? '/' : request, copy).catch(e=>console.warn('Storage unavailable:',e.message))
    }
    return response
  })()
  event.waitUntil(result.then(()=>stored))
  event.respondWith(result)
})