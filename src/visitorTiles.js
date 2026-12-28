import { BufferAttribute, DataArrayTexture, DataTexture, Frustum, LinearFilter, Matrix4, RGFormat, ShaderChunk, Sphere, SRGBColorSpace, Texture, Vector2, Vector3, Vector4 } from 'three'
import pyramid from './visitorPages.json' with { type: 'json' }

const { actors, base, page, gutter } = pyramid
const edge = page + 2 * gutter
const first = 2 * base / page

// Rows for successively finer levels are stacked in one tiny RG8 page table.
// R is the physical array layer plus one (zero means missing), G is its fade.
// Derive LOD before wrapping or selecting a layer. Each layer is bilinear;
// the successive mixes interpolate adjacent mips, skipping unavailable ones.
const sampling = `
uniform highp sampler2DArray visitorAtlas;
uniform highp sampler2D visitorTable;
uniform int visitorLevels;
vec2 visitorEntry(ivec2 cell, int side) {
  ivec2 address = (cell + side) % side;
  address.y += side - ${first};
  return texelFetch(visitorTable, address, 0).rg;
}
vec4 visitorColor(vec4 color, vec2 uv) {
  vec2 dx = dFdx(uv) * ${base}.0, dy = dFdy(uv) * ${base}.0;
  float detail = -0.5 * log2(max(1e-10, max(dot(dx,dx), dot(dy,dy))));
  int side = ${first};
  for (int level = 0; level < visitorLevels; ++level, side *= 2) {
    float weight = clamp(detail - float(level), 0.0, 1.0);
    if (weight <= 0.0) break;
    vec2 scaled = fract(uv) * float(side);
    ivec2 cell = ivec2(scaled);
    vec2 entry = visitorEntry(cell, side);
    if (entry.r == 0.0) continue;
    vec2 local = fract(scaled);
    // A partly resident boundary must approach the same mix on both sides,
    // including at four-way corners. Fully resident neighbors need no blend.
    vec2 border = min(local, 1.0-local) * ${page}.0;
    ivec2 stepTo = ivec2(sign(local-0.5));
    float fade = entry.g;
    if (border.x < 6.0) fade = min(fade, visitorEntry(cell+ivec2(stepTo.x,0),side).g + border.x/6.0);
    if (border.y < 6.0) fade = min(fade, visitorEntry(cell+ivec2(0,stepTo.y),side).g + border.y/6.0);
    if (max(border.x,border.y) < 6.0) fade = min(fade, visitorEntry(cell+stepTo,side).g + max(border.x,border.y)/6.0);
    vec2 st = (local * ${page}.0 + ${gutter}.0) / ${edge}.0;
    float layer = round(255.0 * entry.r) - 1.0;
    color = mix(color, textureLod(visitorAtlas, vec3(st,layer), 0.0), weight * fade);
  }
  return color;
}
`

function patch(material, atlas, table, count) {
  const { onBeforeCompile, customProgramCacheKey } = material
  const key = material.customProgramCacheKey()
  material.customProgramCacheKey = () => `${key}:visitorTiles`
  material.onBeforeCompile = function(shader, renderer) {
    onBeforeCompile.call(this, shader, renderer)
    shader.uniforms.visitorAtlas = atlas
    shader.uniforms.visitorTable = { value: table }
    shader.uniforms.visitorLevels = { value: count }
    // A subpixel triangle can cover just one MSAA sample. Interpolating its
    // UV at the uncovered pixel centre can cross into an unrelated chart.
    const centroid = chunk => chunk.replace('varying vec2 vMapUv;', 'centroid varying vec2 vMapUv;')
    shader.vertexShader = shader.vertexShader.replace('#include <uv_pars_vertex>', centroid(ShaderChunk.uv_pars_vertex))
    shader.fragmentShader = sampling + shader.fragmentShader
      .replace('#include <uv_pars_fragment>', centroid(ShaderChunk.uv_pars_fragment))
      .replace('#include <map_fragment>', ShaderChunk.map_fragment)
      .replace('texture2D( map, vMapUv )', 'visitorColor(texture2D( map, vMapUv ), vMapUv)')
  }
  material.needsUpdate = true
  return () => {
    material.onBeforeCompile = onBeforeCompile
    material.customProgramCacheKey = customProgramCacheKey
    material.needsUpdate = true
  }
}

// Estimate the GPU derivatives from a deterministic sparse sample of the
// actual indexed triangles. This preserves disconnected UV islands and never
// scans the million faces at startup or reads pixels back from the GPU.
function triangleStep(vertices) {
  return 3 * Math.max(1, Math.floor(vertices / 3 / 18000))
}

// The handheld renderer drops uploaded arrays. Keep only the exact corners
// visited by score(), expanded in order, with the scans' original float precision.
function sampleTriangles(geometry) {
  const { position, uv } = geometry.attributes
  const indices = geometry.index?.array
  const count = indices ? indices.length : position.count
  const step = triangleStep(count)
  const vertices = 3 * Math.ceil(count / step)
  const xyz = new BufferAttribute(new Float32Array(vertices * 3), 3)
  const st = new BufferAttribute(new Float32Array(vertices * 2), 2)
  let dst = 0
  for (let i = 0; i < count; i += step) {
    for (let j = i; j < i + 3; j++, dst++) {
      const src = indices ? indices[j] : j
      xyz.setXYZ(dst, position.getX(src), position.getY(src), position.getZ(src))
      st.setXY(dst, uv.getX(src), uv.getY(src))
    }
  }
  return { position: xyz, uv: st }
}

const a = new Vector4(), b = new Vector4(), c = new Vector4()
const clip = new Matrix4(), bounds = new Sphere()
function score({ mesh, levels, sample }, camera, projection, frustum, size) {
  mesh.updateWorldMatrix(true, false)
  const geometry = mesh.geometry
  if (!geometry.boundingSphere) geometry.computeBoundingSphere()
  bounds.copy(geometry.boundingSphere).applyMatrix4(mesh.matrixWorld)
  bounds.radius += .16
  if (!frustum.intersectsSphere(bounds)) return
  const focal = camera.projectionMatrix.elements[5] * size.y / 2
  const depth = -bounds.center.applyMatrix4(camera.matrixWorldInverse).z
  if (focal * bounds.radius < 240 * (depth - bounds.radius)) return
  clip.multiplyMatrices(projection, mesh.matrixWorld)
  const { position, uv } = sample || geometry.attributes
  const indices = sample ? null : geometry.index?.array
  const count = indices ? indices.length : position.count
  const step = sample ? 3 : triangleStep(count)
  const w = size.x / 2, h = size.y / 2
  for (let i = 0; i < count; i += step) {
    const ia = indices ? indices[i] : i
    const ib = indices ? indices[i+1] : i+1
    const ic = indices ? indices[i+2] : i+2
    a.set(position.getX(ia), position.getY(ia), position.getZ(ia), 1).applyMatrix4(clip)
    // Allow for upper-body motion outside the rest-pose silhouette.
    const margin = focal * (position.getY(ia) > 1.2 ? .16 : .06)
    if (a.w <= 0 || Math.abs(a.z) > a.w || (Math.abs(a.x)-a.w)*w > margin || (Math.abs(a.y)-a.w)*h > margin) continue
    b.set(position.getX(ib), position.getY(ib), position.getZ(ib), 1).applyMatrix4(clip)
    c.set(position.getX(ic), position.getY(ic), position.getZ(ic), 1).applyMatrix4(clip)
    if (b.w <= 0 || c.w <= 0) continue
    const x = a.x/a.w, y = a.y/a.w
    const bx = w*(b.x/b.w-x), by = h*(b.y/b.w-y)
    const cx = w*(c.x/c.w-x), cy = h*(c.y/c.w-y)
    const area = bx*cy-by*cx
    if (area <= 0) continue
    const u = uv.getX(ia), v = uv.getY(ia)
    const bu = uv.getX(ib)-u, bv = uv.getY(ib)-v
    const cu = uv.getX(ic)-u, cv = uv.getY(ic)-v
    const ux = bu*cy-cu*by, vx = bv*cy-cv*by
    const uy = cu*bx-bu*cx, vy = cv*bx-bv*cx
    const footprint = base * Math.sqrt(Math.max(ux*ux+vx*vx, uy*uy+vy*vy)) / area
    if (footprint >= 1 || footprint === 0) continue
    // Don't let isolated, nearly collapsed UV triangles on distant scans
    // drive requests. Prefer current coverage to the motion safety margin.
    if (Math.abs(bu*cv-bv*cu) * base * base < .125) continue
    const visible = Math.abs(x) <= 1 && Math.abs(y) <= 1
    const coverage = Math.min(area, 256) * (visible ? 1 : .125) / (1+x*x+y*y)
    const s = u+(bu+cu)/3, t = v+(bv+cv)/3
    let side = first, detail = -Math.log2(footprint)
    for (let level = 0; level < levels.length && detail > 0; level++, side *= 2, detail--) {
      const col = Math.floor((s-Math.floor(s))*side)
      const row = Math.floor((t-Math.floor(t))*side)
      // At macro distances, prioritize the two mips that actually appear in
      // the interpolation. Ancestors still help while finer pages arrive.
      const contribution = level === levels.length-1 ? 1 : Math.max(.2, 2-detail)
      levels[level][row*side+col].weight += coverage * Math.min(1, detail, contribution)
    }
  }
}

async function openCache() {
  try {
    return await globalThis.caches?.open('west-lake-resources')
  } catch (error) {
    if (error.name !== 'SecurityError' && error.name !== 'InvalidStateError') throw error
    console.warn('Persistent storage unavailable; using the HTTP cache for visitor tiles.')
  }
}

async function readTile(hash, cache, signal) {
  const url = `/visitors/${hash}.png`
  const hit = await cache?.match(url, { ignoreVary: true })
  signal.throwIfAborted()
  const response = hit || await fetch(url, { signal, headers: cache ? { 'X-Lake-Asset': '1' } : {} })
  if (!response.ok) throw new Error(`${url}: ${response.status}`)
  const data = await response.blob()
  signal.throwIfAborted()
  if (!hit && cache) await cache.put(url, new Response(data)).catch(error => {
    console.warn('Could not retain visitor tile:', error.message)
  })
  signal.throwIfAborted()
  return createImageBitmap(data, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' })
}

export function visitorTiles(model, renderer, handheld = false) {
  const atlas = { value: null }
  const pages = new Map(), surfaces = new Map(), restore = new Map(), scans = []
  model.traverse(mesh => {
    if (!mesh.isMesh) return
    const material = mesh.material, name = material.name
    if (!Object.hasOwn(actors, name)) return
    if (!surfaces.has(name)) {
      const width = Math.sqrt(actors[name].at(-1).length), height = 2*width-first
      const table = new DataTexture(new Uint8Array(width*height*2), width, height, RGFormat)
      table.needsUpdate = true
      const levels = actors[name].map((hashes, level) => {
        const side = first << level
        return hashes.map((hash, i) => {
          if (!pages.has(hash)) pages.set(hash, { hash, entries: [], weight: 0, fade: 0, slot: -1 })
          const tile = pages.get(hash)
          const offset = 2*((side-first+Math.floor(i/side))*width+i%side)
          tile.entries.push({ table, offset })
          return tile
        })
      })
      surfaces.set(name, { levels, table })
    }
    const { levels, table } = surfaces.get(name)
    if (!restore.has(material)) restore.set(material, patch(material, atlas, table, levels.length))
    scans.push({ mesh, levels, sample: handheld ? sampleTriangles(mesh.geometry) : null })
  })

  const small = globalThis.matchMedia?.('(pointer: coarse)').matches || globalThis.navigator?.deviceMemory <= 4
  const limit = small ? 40 : 96
  const resident = new Set(), free = [], pending = new Map(), ready = new Map()
  const size = new Vector2(), projection = new Matrix4(), frustum = new Frustum()
  const source = new Texture(), destination = new Vector3()
  let cache, disposed = false, wanted = new Set(), next = 0, last = 0

  function select(camera) {
    camera.updateWorldMatrix(true, false)
    renderer.getDrawingBufferSize(size)
    projection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    frustum.setFromProjectionMatrix(projection, camera.coordinateSystem, camera.reversedDepth)
    for (const tile of pages.values()) tile.weight = 0
    for (const scan of scans) score(scan, camera, projection, frustum, size)
    const ranked = []
    for (const tile of pages.values()) {
      if (!tile.weight || tile.failed) continue
      if (resident.has(tile)) tile.weight *= 1.25
      ranked.push(tile)
    }
    ranked.sort((a,b) => b.weight-a.weight)
    return new Set(ranked.slice(0, limit))
  }

  async function request(tile) {
    const controller = new AbortController()
    pending.set(tile, controller)
    try {
      cache ??= openCache()
      const bitmap = await readTile(tile.hash, await cache, controller.signal)
      if (controller.signal.aborted) bitmap.close()
      else ready.set(tile, bitmap)
    } catch (error) {
      if (!controller.signal.aborted) {
        tile.failed = true
        console.warn('Using coarse visitor texture:', error.message)
      }
    } finally {
      pending.delete(tile)
    }
  }

  function discardObsolete() {
    for (const [tile, controller] of pending) if (!wanted.has(tile)) controller.abort()
    for (const [tile, bitmap] of ready) if (!wanted.has(tile)) {
      bitmap.close()
      ready.delete(tile)
    }
  }

  function upload(tile, bitmap) {
    if (!atlas.value) {
      // Allocate immutable GPU storage only on first demand, without a CPU
      // mirror. copyTextureToTexture uploads one decoded bitmap to one layer.
      const texture = new DataArrayTexture(null, edge, edge, limit)
      texture.minFilter = texture.magFilter = LinearFilter
      texture.colorSpace = SRGBColorSpace
      texture.source.dataReady = false
      texture.needsUpdate = true
      atlas.value = texture
      for (let i = limit-1; i >= 0; --i) free.push(i)
    }
    tile.slot = free.pop()
    source.image = bitmap
    renderer.copyTextureToTexture(source, atlas.value, null, destination.set(0, 0, tile.slot))
    source.image = null
    bitmap.close()
    ready.delete(tile)
    resident.add(tile)
  }

  function update(camera, modernVisible) {
    if (disposed || !scans.length) return
    if (!modernVisible) {
      if (wanted.size) { wanted.clear(); discardObsolete() }
      next = 0
      return
    }
    const now = performance.now()
    if (now >= next) {
      wanted = select(camera)
      next = now + 150
      discardObsolete()
    }
    // Bound both network concurrency and the number of live decoded pages.
    // Upload at most one per frame, even when all requests hit disk cache.
    for (const tile of wanted) {
      if (pending.size + ready.size >= 3) break
      if (!tile.failed && !resident.has(tile) && !pending.has(tile) && !ready.has(tile)) request(tile)
    }
    if (ready.size && resident.size < limit) upload(...ready.entries().next().value)
    const step = Math.min(.25, (now-last)/200)
    last = now
    for (const tile of resident) {
      const needed = wanted.has(tile)
      if (needed && tile.fade === 1) continue
      tile.fade = Math.min(1, Math.max(0, tile.fade + (needed ? step : -step)))
      if (!needed && !tile.fade) {
        resident.delete(tile)
        free.push(tile.slot)
        tile.slot = -1
      }
      for (const { table, offset } of tile.entries) {
        table.image.data[offset] = tile.slot+1
        table.image.data[offset+1] = Math.round(tile.fade*255)
        table.needsUpdate = true
      }
    }
  }

  function resetAtlas() {
    // There is intentionally no CPU backing store to re-upload on restore.
    for (const { table } of surfaces.values()) {
      table.image.data.fill(0)
      table.needsUpdate = true
    }
    for (const tile of resident) {
      tile.fade = 0
      tile.slot = -1
    }
    resident.clear()
    free.length = 0
    atlas.value?.dispose()
    atlas.value = null
  }
  if (scans.length) renderer.domElement.addEventListener('webglcontextrestored', resetAtlas)

  function dispose() {
    disposed = true
    if (scans.length) renderer.domElement.removeEventListener('webglcontextrestored', resetAtlas)
    wanted.clear()
    discardObsolete()
    for (const undo of restore.values()) undo()
    for (const { table } of surfaces.values()) table.dispose()
    atlas.value?.dispose()
  }
  return { update, dispose }
}
