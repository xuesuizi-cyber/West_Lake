import test from 'node:test'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { runInNewContext } from 'node:vm'
import { readFileSync } from 'node:fs'
import { fetchAssets, readResource } from '../src/assets.js'

const origin = 'https://localhost'
const block = 2 * 1024 * 1024
const hash = bytes => createHash('sha256').update(bytes).digest('hex').slice(0,20)
const path = bytes => `/views/${hash(bytes)}.bin`
const signal = () => new AbortController().signal
function install(t, name, value) {
  const old = Object.getOwnPropertyDescriptor(globalThis, name)
  Object.defineProperty(globalThis, name, { value, configurable:true, writable:true })
  t.after(() => old ? Object.defineProperty(globalThis, name, old) : delete globalThis[name])
}
function storage(t) {
  const files = new Map()
  const key = item => new URL(item.url ?? item, origin).href
  const cache = {
    async match(url) { return files.get(key(url))?.clone() },
    async delete(url) { return files.delete(key(url)) },
    async keys() { return Array.from(files.keys(), url => new Request(url)) },
    async put(url, data) { files.set(key(url), data) }
  }
  install(t, 'caches', { open: async () => cache })
  return cache
}

test('a same-size corrupt hit is replaced, visitors work without a known length', async t => {
  const cache = storage(t), stats = {}
  const url = `/visitors/${hash('tile')}.png`
  await cache.put(url, new Response('fake'))
  const get = t.mock.method(globalThis, 'fetch', async (_, init) => {
    assert.equal(init.cache, 'reload')
    assert.equal(init.headers['X-Lake-Asset'], '1')
    return new Response('tile')
  })
  for (let i = 0; i < 2; i++) assert.equal(await (await readResource(url, undefined, signal(), {stats})).text(), 'tile')
  assert.equal(get.mock.callCount(), 1)
  assert.equal(stats.cacheBytes, 4)
})

test('versioned art rejects an incorrect digest and never caches those bytes', async t => {
  const cache = storage(t), url = '/sky.hdr?v=' + hash('good').slice(0,16)
  t.mock.method(globalThis, 'fetch', async () => new Response('evil'))
  await assert.rejects(readResource(url, 4, signal(), {retries:0}), {code:'INTEGRITY'})
  assert.equal(await cache.match(url), undefined)
})

for (const behavior of ['resume', 'ignore', 'wrong-range']) {
  test(`a later visit recovers a persisted prefix: ${behavior}`, async t => {
    const cache = storage(t), stats = {}
    const bytes = Buffer.alloc(block + 3, 1)
    bytes.write('end', block)
    const url = path(bytes)
    const get = t.mock.method(globalThis, 'fetch', async (_, { headers }) => {
      if (!headers.Range) return new Response(bytes.subarray(0, block + 1))
      assert.equal(headers.Range, `bytes=${block}-`)
      if (behavior === 'ignore') return new Response(bytes)
      const start = behavior === 'resume' ? block : 0
      return new Response('end', {status:206, headers:{'Content-Range':`bytes ${start}-${block+2}/${block+3}`}})
    })
    await assert.rejects(readResource(url, bytes.length, signal(), {retries:0}), {code:'NETWORK'})
    assert.equal(await cache.match(url), undefined)
    const tail = readResource(url, bytes.length, signal(), {stats,retries:0})
    if (behavior === 'wrong-range') {
      await assert.rejects(tail, {code:'INTEGRITY'})
      assert.equal((await cache.keys()).length, 0)
    } else {
      assert.deepEqual(Buffer.from(await (await tail).arrayBuffer()), bytes)
      assert.equal(stats.networkBytes, behavior === 'resume' ? 3 : bytes.length)
      assert.deepEqual((await cache.keys()).map(r => r.url), [origin + url])
    }
    assert.equal(get.mock.callCount(), 2)
  })
}

test('retry a transient status only, with monotonic progress and no blind 404 retries', async t => {
  const phases = [], stats = {}
  const get = t.mock.method(globalThis, 'fetch', async () => {
    if (stats.requests === 1) return new Response(null, {status:503})
    if (stats.requests === 2) return new Response('ok')
    return new Response(null, {status:404})
  })
  const report = (n, total, phase, extra) => phases.push({n,total,phase,attempt:extra.attempt})
  await readResource('/first', 2, signal(), {report,stats})
  assert.deepEqual(phases[0], {n:0,total:2,phase:'retry',attempt:2})
  assert.deepEqual(phases.at(-1), {n:2,total:2,phase:'network',attempt:2})
  await assert.rejects(readResource('/missing', 2, signal(), {stats}), {code:'HTTP',status:404})
  assert.equal(get.mock.callCount(), 3)
})

test('a stalled body times out; closing during backoff prevents another GET', async t => {
  const controller = new AbortController()
  const get = t.mock.method(globalThis, 'fetch', async (_, {signal}) => new Response(new ReadableStream({
    start(stream) { signal.addEventListener('abort', () => stream.error(signal.reason)) }
  })))
  await assert.rejects(readResource('/stuck', 1, signal(), {timeoutMs:5,retries:0}), {code:'TIMEOUT'})
  const report = (_, __, phase) => { if (phase === 'retry') controller.abort() }
  await assert.rejects(readResource('/stuck', 1, controller.signal, {timeoutMs:5,report}), {name:'AbortError'})
  assert.equal(get.mock.callCount(), 2)
})

test('CacheStorage open, read and write failures do not block the scene', async t => {
  const cache = storage(t), stats = {}
  const denied = async () => { throw new Error('storage disabled') }
  cache.match = cache.put = denied
  t.mock.method(globalThis, 'fetch', async () => new Response('ok'))
  assert.equal(await (await readResource('/map', 2, signal(), {stats})).text(), 'ok')
  globalThis.caches = {open:denied}
  assert.equal(await (await readResource('/sky', 2, signal(), {stats})).text(), 'ok')
  assert.equal(stats.cacheErrors, 3)
})

test('an online event wakes the interrupted asset instead of restarting the scene', async t => {
  const events = new EventTarget(), phases = []
  install(t, 'navigator', {onLine:false})
  install(t, 'addEventListener', events.addEventListener.bind(events))
  install(t, 'removeEventListener', events.removeEventListener.bind(events))
  t.mock.method(globalThis, 'fetch', async () => {
    if (!navigator.onLine) throw new TypeError('offline')
    return new Response('ok')
  })
  const report = (_, __, phase) => {
    phases.push(phase)
    if (phase === 'offline') queueMicrotask(() => {
      navigator.onLine = true
      events.dispatchEvent(new Event('online'))
    })
  }
  assert.equal(await (await readResource('/offline', 2, signal(), {report})).text(), 'ok')
  assert.deepEqual(phases, ['offline','network'])
})

test('a KTX2 cache hit must match the SHA-256 name before transfer', async t => {
  const cache = storage(t), url = `/ktx/${hash('texture')}.ktx2`
  await cache.put(url, new Response('corrupt'))
  t.mock.method(globalThis, 'fetch', async () => new Response('texture'))
  const bytes = await readResource(url, 7, signal(), {asBuffer:true})
  assert.equal(new TextDecoder().decode(bytes), 'texture')
})

test('verified mesh bytes are transferable directly and rereadable from cache', async t => {
  storage(t)
  const get = t.mock.method(globalThis, 'fetch', async () => new Response('mesh'))
  for (let i = 0; i < 2; i++) {
    const bytes = await readResource(path('mesh'), 4, signal(), {asBuffer:true})
    const transferred = structuredClone(bytes, {transfer:[bytes]})
    assert.equal(new TextDecoder().decode(transferred), 'mesh')
  }
  assert.equal(get.mock.callCount(), 1)
})

test('quota pressure evicts least recently accessed scene bytes, preserving shell and recent hits', async t => {
  const cache = storage(t), stats = {}
  for (const key of ['/', '/views/a', '/views/b']) await cache.put(key, new Response('ok'))
  await readResource('/views/a', 2, signal(), {stats})
  const put = cache.put
  cache.put = async (...args) => {
    if ((await cache.keys()).length >= 3) throw new DOMException('full','QuotaExceededError')
    return put(...args)
  }
  t.mock.method(globalThis, 'fetch', async () => new Response('ok'))
  await readResource('/views/c', 2, signal(), {stats})
  assert.equal(stats.evictions, 1)
  assert.deepEqual((await cache.keys()).map(r => new URL(r.url).pathname), ['/', '/views/a', '/views/c'])
})

test('LOD streams replace only mesh data; root URLs, motion data, refinement and totals survive', async t => {
  install(t, '__art__', {'sky.hdr':'/sky','ripples.webp':'/water'})
  install(t, '__sizes__', {'sky.hdr':1,'ripples.webp':1})
  const view = { sky:'sky.hdr', cloth:{robe:{file:'cloth.bin'}}, model:'model.gltf', files:{'model.gltf':9,'orig.bin':9,'cloth.bin':1,'tex.png':9} }
  const lod = { model:'tiny.gltf', files:{'tiny.gltf':1,'tiny.bin':1} }
  const ladders = {'tex.png':[['root.png',1],['tex.png',9]]}
  const urls = [], progress = []
  t.mock.method(globalThis, 'fetch', async url => { urls.push(url); return new Response('x') })
  const resources = await fetchAssets(view, false, signal(), (n,total) => progress.push([n,total]), ladders, {lod,handheld:true})
  assert.deepEqual(urls.sort(), ['/lod/tiny.gltf','/mips/root.png','/sky','/views/cloth.bin','/water'])
  assert.match(resources.manager.resolveURL('/lod/../views/tex.png'), /^blob:/)
  assert.equal(new TextDecoder().decode(await resources.getChunk('/lod/tiny.bin')), 'x')
  assert.deepEqual(progress.at(-1), [6,6])
  resources.release()
  assert.equal(await (await resources.read('/higher', 1)).text(), 'x')
})

test('desktop overlaps a slow sky with mesh data, without duplicate GETs or counting bytes twice', async t => {
  install(t, '__art__', {'sky.hdr':'/sky','ripples.webp':'/water'})
  install(t, '__sizes__', {'sky.hdr':1,'ripples.webp':1})
  const view = {sky:'sky.hdr',cloth:{},files:{}}
  const lod = {files:{'a.bin':1,'b.bin':1,'c.bin':1}}
  const requests = [], progress = []
  let finishSky
  const sky = new Promise(resolve => { finishSky = resolve })
  t.mock.method(globalThis, 'fetch', async url => {
    requests.push(url)
    if (url === '/sky') await sky
    return new Response('x')
  })
  const load = fetchAssets(view, false, signal(), n => progress.push(n), {}, {lod,concurrency:5})
  await new Promise(resolve => setImmediate(resolve))
  const early = requests.slice()
  finishSky()
  const resources = await load
  t.after(resources.release)
  assert.ok(early.includes('/sky') && early.includes('/lod/a.bin'))
  assert.ok(!early.includes('/lod/b.bin'))
  for (const name of ['b','a','c']) {
    assert.equal(new TextDecoder().decode(await resources.getChunk(`/lod/${name}.bin`)), 'x')
  }
  assert.equal(requests.length, 5)
  assert.equal(progress.at(-1), 5)
})
test('worker bypasses range and page-managed requests, and storage denial still uses a single GET', async () => {
  const handlers = {}, self = {addEventListener(name, handler) { handlers[name] = handler }}
  let requests = 0
  runInNewContext(readFileSync(new URL('../src/worker.js', import.meta.url), 'utf8'), {
    self, URL, location:{origin}, assets:new Set(['/item']), caches:{open:async () => {throw new Error('blocked')}},
    fetch:async () => { requests++; return new Response('ok') }
  })
  for (const headers of [{'X-Lake-Asset':'1'}, {Range:'bytes=1-'}]) {
    handlers.fetch({request:new Request(origin+'/item',{headers})})
  }
  assert.equal(requests, 0)
  let response, stored
  handlers.fetch({request:new Request(origin+'/item'), respondWith(p){response=p}, waitUntil(p){stored=p}})
  assert.equal(await (await response).text(), 'ok')
  await stored
  assert.equal(requests, 1)
})
