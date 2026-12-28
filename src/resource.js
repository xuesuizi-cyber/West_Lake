import { openCache, lookup, discard, store } from './resourceCache.js'

const block = 2 * 1024 * 1024
const counters = ['networkBytes','cacheBytes','resumedBytes','hits','requests','retries','cacheErrors','evictions']

export function resourceStats(stats = {}) {
  for (const name of counters) stats[name] ??= 0
  return stats
}

function failure(url, code, status) {
  return Object.assign(new Error(`${url}: ${code}${status ? ' ' + status : ''}`), { url, code, status })
}

function fingerprint(url) {
  const { pathname, searchParams } = new URL(url, globalThis.location?.origin ?? 'https://localhost')
  const version = searchParams.get('v')
  if (/^(?:[a-f0-9]{2}){8,32}$/.test(version)) return version
  return /^\/(?:views|lod|mips|ktx|visitors)\/([a-f0-9]{20})\./.exec(pathname)?.[1]
}

async function verified(data, size, hash, asBuffer) {
  if (!data.size || (size != null && size !== data.size)) return
  // Unsecured LAN previews have no Web Crypto or CacheStorage.
  if (!hash || !globalThis.crypto?.subtle) return asBuffer ? data.arrayBuffer() : data
  const bytes = await data.arrayBuffer()
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))
  for (let i = 0; i < hash.length; i += 2) {
    if (digest[i / 2] !== parseInt(hash.slice(i, i + 2), 16)) return
  }
  // Transfer the already materialized backing store to the mesh decoder.
  return asBuffer ? bytes : data
}

function pause(signal, ms, offline) {
  signal.throwIfAborted()
  return new Promise((resolve, reject) => {
    const done = () => {
      clearTimeout(timer)
      signal.removeEventListener('abort', done)
      if (offline) globalThis.removeEventListener?.('online', done)
      if (signal.aborted) reject(signal.reason)
      else resolve()
    }
    const timer = setTimeout(done, ms)
    signal.addEventListener('abort', done, { once: true })
    if (offline) globalThis.addEventListener?.('online', done, { once: true })
  })
}

function retryable(error) {
  if (error.code === 'HTTP') return [408,425,429,500,502,503,504].includes(error.status)
  return ['NETWORK','TIMEOUT','INTEGRITY','OFFLINE'].includes(error.code)
}

// Share immutable bodies within one cancellation scope. A mesh worker takes
// ownership of its transferable buffer, so those requests use getChunk's queue.
const requests = new WeakMap()
export async function readResource(url, size, signal, options = {}) {
  if (options.asBuffer) return receive(url, size, signal, options)
  let active = requests.get(signal)
  if (!active) requests.set(signal, active = new Map())
  const key = `${url}:${size}`
  if (active.has(key)) {
    const data = await active.get(key)
    options.report?.(data.size, size, 'network', { url, stats:options.stats })
    return data
  }
  const pending = receive(url, size, signal, options)
  active.set(key, pending)
  try { return await pending }
  finally { active.delete(key) }
}

// Normal downloads use one GET, not a chain of range round-trips. Checkpoint
// completed blocks as the body arrives, then request just the tail after a
// disconnect. Only a verified whole file is ever published under its real URL.
async function receive(url, size, signal, options) {
  const { report, retries = 5, timeoutMs = 20000 } = options
  const stats = resourceStats(options.stats)
  signal.throwIfAborted()
  const cache = await openCache(stats)
  const hash = fingerprint(url)
  const hit = await lookup(cache, url, stats)
  signal.throwIfAborted()
  let attempt = 1, highWater = 0, reload = false
  function progress(bytes, phase = 'network', extra) {
    highWater = Math.max(highWater, Math.min(size ?? bytes, bytes))
    report?.(highWater, size, phase, { url, attempt, stats, ...extra })
  }
  if (hit) {
    const result = await verified(hit, size, hash, options.asBuffer)
    if (result) {
      signal.throwIfAborted()
      stats.hits++
      stats.cacheBytes += hit.size
      progress(hit.size)
      return result
    }
    await discard(cache, url, stats)
    reload = true
  }

  const parts = []
  const partKey = i => `${url}${url.includes('?') ? '&' : '?'}lake-block=${size}-${i}`
  const resumable = size > block
  if (cache && resumable) {
    while ((parts.length + 1) * block < size) {
      signal.throwIfAborted()
      const part = await lookup(cache, partKey(parts.length), stats)
      if (part?.size !== block) break
      parts.push(part)
    }
    if (parts.length) progress(parts.length * block)
  }
  let stored = parts.length
  async function clearParts() {
    parts.length = 0
    while (stored) await discard(cache, partKey(--stored), stats)
  }

  async function download() {
    const controller = new AbortController()
    const abort = () => controller.abort(signal.reason)
    signal.addEventListener('abort', abort, { once: true })
    let timer
    function arm() {
      timer = setTimeout(() => controller.abort(failure(url, 'TIMEOUT')), timeoutMs)
    }
    let received = parts.length * block
    const headers = { 'X-Lake-Asset': '1' }
    if (received) headers.Range = `bytes=${received}-`
    try {
      stats.requests++
      arm()
      const response = await fetch(url, { headers, signal: controller.signal, cache: reload ? 'reload' : 'default' })
      clearTimeout(timer)
      if (response.status === 206) {
        const range = response.headers.get('content-range')
        if (!received || range !== `bytes ${received}-${size - 1}/${size}`) throw failure(url, 'INTEGRITY', 206)
        stats.resumedBytes += received
      } else if (response.status === 200) {
        // An origin without Range support may send the entire object instead.
        if (received) await clearParts()
        received = 0
      } else {
        if (received && response.status === 416) throw failure(url, 'INTEGRITY', 416)
        const error = failure(url, 'HTTP', response.status)
        const retry = response.headers.get('retry-after')
        if (retry) error.delayMs = /^\d+$/.test(retry) ? Number(retry) * 1000 : Date.parse(retry) - Date.now()
        throw error
      }
      const encoding = response.headers.get('content-encoding')
      const checkpoint = resumable && (!encoding || encoding === 'identity')
      const type = response.headers.get('content-type') ?? ''
      if (!response.body) throw failure(url, 'INTEGRITY')
      const reader = response.body.getReader()
      const pending = []
      let buffered = 0
      while (true) {
        controller.signal.throwIfAborted()
        arm()
        const { value, done } = await reader.read()
        clearTimeout(timer)
        if (done) break
        received += value.byteLength
        stats.networkBytes += value.byteLength
        if (size != null && received > size) throw failure(url, 'INTEGRITY')
        if (received > highWater && received !== size) progress(received)
        let start = 0
        while (checkpoint && buffered + value.byteLength - start >= block && (parts.length + 1) * block < size) {
          const end = start + block - buffered
          pending.push(value.subarray(start, end))
          const chunk = new Blob(pending)
          pending.length = buffered = 0
          start = end
          parts.push(chunk)
          if (cache && stored === parts.length - 1 && await store(cache, partKey(stored), chunk, stats)) stored++
        }
        if (start < value.byteLength) {
          pending.push(start ? value.subarray(start) : value)
          buffered += value.byteLength - start
        }
      }
      if (size != null && received < size) throw failure(url, 'NETWORK')
      return new Blob(parts.length ? parts.concat(pending) : pending, { type })
    } catch (error) {
      signal.throwIfAborted()
      controller.signal.throwIfAborted()
      if (error.name === 'AbortError' || typeof error.code === 'string') throw error
      if (!(error instanceof TypeError)) throw error
      throw failure(url, globalThis.navigator?.onLine === false ? 'OFFLINE' : 'NETWORK')
    } finally {
      clearTimeout(timer)
      controller.abort()
      signal.removeEventListener('abort', abort)
    }
  }

  for (;;) {
    signal.throwIfAborted()
    try {
      const data = await download()
      signal.throwIfAborted()
      const result = await verified(data, size, hash, options.asBuffer)
      if (!result) throw failure(url, 'INTEGRITY')
      signal.throwIfAborted()
      if (await store(cache, url, data, stats)) await clearParts()
      signal.throwIfAborted()
      progress(data.size)
      return result
    } catch (error) {
      signal.throwIfAborted()
      if (error.code === 'INTEGRITY') await clearParts()
      if (!retryable(error) || attempt > retries) throw error
      reload = true
      const offline = error.code === 'OFFLINE'
      const delayMs = offline ? 30000 : Math.max(error.delayMs || 0, (450 + Math.random() * 100) * 2 ** (attempt - 1))
      stats.retries++
      attempt++
      progress(highWater, offline ? 'offline' : 'retry', { code: error.code, status: error.status, delayMs })
      await pause(signal, delayMs, offline)
    }
  }
}
