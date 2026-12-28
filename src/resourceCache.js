// Share immutable URL keys with the service worker and older, still open tabs.
// A storage failure must never turn a successful network response into an error.
const bucket = 'west-lake-resources'
let storage, opening, eviction
const recent = new Map()
let sequence = 0

function key(url) {
  return new URL(url, globalThis.location?.origin ?? 'https://localhost').href
}

export async function openCache(stats) {
  try {
    if (!globalThis.caches) return
    if (storage !== globalThis.caches) {
      storage = globalThis.caches
      opening = null
      recent.clear()
    }
    opening ??= storage.open(bucket)
    return await opening
  } catch {
    opening = null
    stats.cacheErrors++
  }
}

export async function lookup(cache, url, stats) {
  if (!cache) return
  try {
    const response = await cache.match(url, { ignoreVary: true })
    if (response?.status !== 200) return
    const data = await response.blob()
    recent.set(key(url), ++sequence)
    return data
  } catch {
    stats.cacheErrors++
  }
}

export async function discard(cache, url, stats) {
  if (!cache) return
  try {
    if (await cache.delete(url, { ignoreVary: true })) recent.delete(key(url))
  } catch {
    stats.cacheErrors++
  }
}

// Cache.keys retains insertion order for entries untouched this session. Sort
// those first, then by last access. Never evict the shell or unrelated caches.
async function makeRoom(cache, url, size, stats) {
  const current = key(url)
  const candidates = (await cache.keys()).filter(request => {
    const { pathname } = new URL(request.url)
    return /^\/(views|mips|ktx|lod|visitors)\//.test(pathname) && !request.url.startsWith(current)
  })
  candidates.sort((a,b) => (recent.get(a.url) ?? 0) - (recent.get(b.url) ?? 0))
  let freed = 0, count = 0
  for (const request of candidates) {
    const response = await cache.match(request, { ignoreVary: true })
    if (!response) continue
    const bytes = Number(response.headers.get('content-length')) || (await response.blob()).size
    if (await cache.delete(request, { ignoreVary: true })) {
      recent.delete(request.url)
      stats.evictions++
      freed += bytes
      if (freed >= size || ++count >= 64) break
    }
  }
}

export async function store(cache, url, data, stats) {
  if (!cache) return false
  const put = () => cache.put(url, new Response(data, { headers: { 'Content-Length': String(data.size) } }))
  try {
    try {
      await put()
    } catch (error) {
      if (error.name !== 'QuotaExceededError') throw error
      eviction ??= makeRoom(cache, url, data.size, stats).finally(() => { eviction = null })
      await eviction
      await put()
    }
    recent.set(key(url), ++sequence)
    return true
  } catch {
    stats.cacheErrors++
    return false
  }
}
