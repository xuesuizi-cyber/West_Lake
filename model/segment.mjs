const target = 12 * 1024 * 1024
const limit = 48 * 1024 * 1024

export function segment(json, resources) {
  const buffers = json.buffers ?? []
  const ranges = buffers.map(() => [])
  for (const view of json.bufferViews ?? []) {
    ranges[view.buffer].push(view)
    const compressed = view.extensions?.EXT_meshopt_compression
    if (compressed) ranges[compressed.buffer].push(compressed)
  }

  // Reuse each original slot for its first part. In particular, the URI-less
  // meshopt fallback buffer describes decoded offsets and must never move.
  ranges.forEach((refs, index) => {
    const buffer = buffers[index]
    if (!buffer.uri || buffer.byteLength <= target) return
    const bytes = resources[buffer.uri]
    if (bytes.byteLength < buffer.byteLength) throw new Error(`Truncated buffer ${buffer.uri}`)
    refs.sort((a, b) => (a.byteOffset ?? 0) - (b.byteOffset ?? 0) || b.byteLength - a.byteLength)

    let start = 0, end = 0, part = index
    function publish(cut) {
      const uri = part === index ? buffer.uri : `${buffer.uri}.${part}.bin`
      if (part !== index && Object.hasOwn(resources, uri)) throw new Error(`Duplicate resource ${uri}`)
      const data = bytes.subarray(start, Math.max(end, cut))
      resources[uri] = data
      buffers[part] = { ...buffer, uri, byteLength: data.byteLength }
      part = buffers.length
      start = end = cut
    }

    for (const ref of refs) {
      const offset = ref.byteOffset ?? 0
      const stop = offset + ref.byteLength
      if (stop > buffer.byteLength || ref.byteLength > limit) {
        throw new Error(`Invalid range ${offset}:${stop} in ${buffer.uri}`)
      }
      // Keep the original alignment even for overlapping or unaligned views.
      // A single large stream is indivisible; never split its encoded bytes.
      const aligned = offset - offset % 4
      while (stop > end && stop - start > target && aligned > start) {
        publish(Math.min(aligned, Math.max(start + target, Math.ceil(end / 4) * 4)))
      }
      end = Math.max(end, stop)
      ref.buffer = part
      ref.byteOffset = offset - start
    }
    // Preserve padding and unused bytes, even for unreferenced buffers.
    while (buffer.byteLength - start > target && end < buffer.byteLength) {
      publish(Math.max(start + target, Math.ceil(end / 4) * 4))
    }
    if (start < buffer.byteLength) publish(buffer.byteLength)
  })
}
