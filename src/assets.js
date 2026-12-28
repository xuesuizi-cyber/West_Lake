import { LoadingManager } from 'three'
import { readResource, resourceStats } from './resource.js'

export { readResource }

function parallelism(options) {
  const connection = globalThis.navigator?.connection
  if (connection?.saveData || /2g/.test(connection?.effectiveType)) return 1
  if (connection?.effectiveType === '3g' || connection?.rtt >= 500 || connection?.downlink < 1.5) return 2
  const tier = options.settings?.tier
  const lanes = options.concurrency ?? (options.handheld ? 3 : [2, 3, 5, 6][tier] ?? 4)
  return Math.max(1, Math.min(connection?.rtt >= 250 ? 3 : 8, lanes))
}

// Bind logical glTF URLs to small prefiltered roots. The original files stay
// available for refinement after the initial object URLs have been released.
export async function fetchAssets(view, night, signal, report, ladders, options = {}) {
  signal.throwIfAborted()
  const manager = new LoadingManager(), urls = new Map(), queue = [], chunks = new Map()
  const stats = resourceStats(options.stats)
  const { lod, timeoutMs, retries } = options
  const settings = { stats, timeoutMs, retries }
  const fields = new Set([...Object.values(view.cloth), view.visitors, view.clearance].filter(Boolean).map(f => f.file))
  const ladder = name => ladders?.[name.slice(name.lastIndexOf('/') + 1)]
  let total = 0, loaded = 0
  function enqueue(name, logical, size) {
    let url = logical
    const levels = ladder(name)
    if (levels?.length > 1) {
      url = '/mips/' + levels[0][0]
      size = levels[0][1]
    }
    total += size
    if (ladders && name.endsWith('.bin') && !fields.has(name)) chunks.set(url, size)
    else queue.push({ logical, url, size })
  }
  for (const [name,size] of Object.entries(view.files)) {
    if (lod && (name === view.model || (name.endsWith('.bin') && !fields.has(name)))) continue
    enqueue(name, '/views/' + name, size)
  }
  if (lod) for (const [name,size] of Object.entries(lod.files)) enqueue(name, '/lod/' + name, size)
  for (const name of [view.sky, 'ripples.webp', ...(night ? ['lunar.jpg'] : [])]) enqueue(name, __art__[name], __sizes__[name])

  const loading = new AbortController()
  const cancel = () => loading.abort(signal.reason)
  signal.addEventListener('abort', cancel, { once: true })
  const pending = new Map(), measured = new Set()
  function release() {
    signal.removeEventListener('abort', cancel)
    loading.abort()
    pending.clear()
    for (const url of urls.values()) URL.revokeObjectURL(url)
    urls.clear()
  }
  function read(url, size) {
    return readResource(url, size, signal, settings)
  }
  function initial(url, size) {
    let received = 0
    return readResource(url, size, loading.signal, {
      ...settings,
      asBuffer: chunks.has(url),
      report(bytes, _, phase, extra) {
        if (loading.signal.aborted) return
        loaded += bytes - received
        received = bytes
        report(loaded, total, phase, extra)
      }
    })
  }

  // Limit bytes as well as request count: fetching, hashing and committing
  // several large files at once can otherwise exhaust a mobile tab's memory.
  queue.sort((a,b) => b.size - a.size)
  let pressure = 0, successes = 0
  function lanes() { return Math.max(1, parallelism(options) - pressure) }
  async function bootstrap() {
    let index = 0, active = 0, bytes = 0, meshBytes = 0
    return new Promise((resolve, reject) => {
      // Overlap the first mesh with texture requests on desktop. Count it
      // against both caps, but don't delay parsing if the mesh is still in flight.
      prefetch(1)
      for (const [url, request] of pending) {
        meshBytes = chunks.get(url)
        request.then(() => { meshBytes = 0; schedule() })
      }
      function schedule() {
        if (loading.signal.aborted) return reject(loading.signal.reason)
        if (index === queue.length && !active) return resolve()
        const limit = lanes()
        while (index < queue.length && active + Number(meshBytes > 0) < limit) {
          const { logical, url, size } = queue[index]
          if ((active || meshBytes) && bytes + meshBytes + size > limit * 6 * 1024 * 1024) break
          index++
          active++
          bytes += size
          const before = stats.retries
          initial(url, size).then(data => {
            loading.signal.throwIfAborted()
            urls.set(logical, URL.createObjectURL(data))
            if (stats.retries !== before) {
              pressure = Math.min(pressure + 1, parallelism(options) - 1)
              successes = 0
            } else if (pressure && ++successes >= 4) {
              pressure--
              successes = 0
            }
            active--
            bytes -= size
            schedule()
          }).catch(reject)
        }
      }
      schedule()
    })
  }

  // The generated manifest follows glTF buffer order. Hold at most 16 MiB
  // ahead of the decoder, and never let a speculative failure go unhandled.
  function prefetch(limit = lanes() >= 5 ? 2 : 1) {
    if (pending.size >= limit || lanes() < 4 || options.handheld) return
    let available = 16 * 1024 * 1024
    for (const url of pending.keys()) available -= chunks.get(url)
    for (const [url, size] of chunks) {
      if (measured.has(url)) continue
      if (size > available) break
      available -= size
      measured.add(url)
      pending.set(url, initial(url, size).then(bytes => ({ bytes }), error => ({ error })))
      if (pending.size >= limit) break
    }
  }
  async function getChunk(url) {
    loading.signal.throwIfAborted()
    const size = chunks.get(url)
    let bytes
    if (pending.has(url)) {
      const result = await pending.get(url)
      pending.delete(url)
      if (result.error) throw result.error
      bytes = result.bytes
    } else if (measured.has(url)) {
      bytes = await readResource(url, size, loading.signal, { ...settings, asBuffer: true })
    } else {
      measured.add(url)
      bytes = await initial(url, size)
    }
    loading.signal.throwIfAborted()
    prefetch()
    return bytes
  }
  try {
    await bootstrap()
    signal.throwIfAborted()
    prefetch()
  } catch (error) {
    release()
    throw error
  }
  manager.setURLModifier(url => urls.get(url.replace(/^\/lod\/\.\.\/views\//, '/views/')) ?? url)
  return { manager, release, getChunk, read, ladder, stats }
}
