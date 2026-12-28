import { LoaderUtils } from 'three'

const name = 'EXT_meshopt_compression'

// GLTFParser caches a promise per bufferView. Never ask it for a 'buffer':
// that would keep the entire compressed scene alive alongside its attributes.
export function meshStreams(loader, signal, getChunk) {
  const pending = new Map()
  let active, worker, failure

  function stop(error) {
    if (failure) return
    failure = error
    signal.removeEventListener('abort', abort)
    worker?.terminate()
    worker = null
    if (active) for (const job of active) job.reject(error)
    active = null
    for (const jobs of pending.values()) for (const job of jobs) job.reject(error)
    pending.clear()
  }

  function abort() {
    stop(signal.reason)
  }
  function close() {
    stop(signal.reason ?? new DOMException('Mesh decoder closed', 'AbortError'))
    loader.unregister(plugin)
  }

  async function next() {
    const url = pending.keys().next().value
    if (url === undefined) return
    // Leave the batch open while fetching: Three fans out dependencies as
    // scenes, skins, animations and primitives are discovered asynchronously.
    try {
      const bytes = await getChunk(url)
      if (failure) return
      active = pending.get(url)
      pending.delete(url)
      // A worker owns exactly one physical buffer. Terminating it also frees
      // meshopt's WASM high-water allocation before the next download starts.
      worker = new Worker(new URL('./meshDecoder.js', import.meta.url), { type: 'module' })
      worker.onerror = event => stop(event.error ?? new Error(event.message))
      worker.onmessageerror = () => stop(new Error(`Cannot deserialize mesh data from ${url}`))
      let received = 0
      worker.onmessage = ({ data }) => {
        if (failure) return
        if (data.error) return stop(new Error(`${url}: ${data.error}`))
        for (const buffer of data) active[received++].resolve(buffer)
        if (received === active.length) {
          worker.terminate()
          worker = active = null
          next()
        }
      }
      worker.postMessage({ bytes, ranges: active.map(job => job.range) }, [bytes])
    } catch (error) {
      stop(error)
    }
  }

  function plugin({ json, options }) {
    return {
      name,
      loadBufferView(index) {
        if (failure) return Promise.reject(failure)
        const view = json.bufferViews[index]
        const compressed = view.extensions?.[name]
        const range = compressed ?? view
        const { uri } = json.buffers[range.buffer]
        if (!uri) return null // Embedded GLB data stays with the stock parser.
        if (compressed && compressed.count * compressed.byteStride !== view.byteLength) {
          return Promise.reject(new Error(`Invalid decoded length for bufferView ${index}`))
        }
        const url = LoaderUtils.resolveURL(uri, options.path)
        return new Promise((resolve, reject) => {
          const idle = !active && !pending.size
          if (!pending.has(url)) pending.set(url, [])
          pending.get(url).push({ range, resolve, reject })
          if (idle) next()
        })
      }
    }
  }

  signal.throwIfAborted()
  loader.register(plugin)
  signal.addEventListener('abort', abort, { once: true })
  return close
}
