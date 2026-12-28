import { MeshoptDecoder } from 'meshoptimizer/decoder'

self.onmessage = async ({ data: { bytes, ranges } }) => {
  try {
    await MeshoptDecoder.ready
    let batch = []
    for (const { byteOffset = 0, byteLength, count, byteStride, mode, filter } of ranges) {
      const source = new Uint8Array(bytes, byteOffset, byteLength)
      if (count !== undefined) {
        const target = new Uint8Array(count * byteStride)
        MeshoptDecoder.decodeGltfBuffer(target, count, byteStride, source, mode, filter)
        batch.push(target.buffer)
      } else {
        batch.push(ranges.length === 1 && byteLength === bytes.byteLength ? bytes : source.slice().buffer)
      }
      // Each message is a separate task on the main thread. Bound the number
      // of geometry promises Three will process in one microtask checkpoint.
      if (batch.length === 128) {
        self.postMessage(batch, batch)
        batch = []
      }
    }
    if (batch.length) self.postMessage(batch, batch)
  } catch (error) {
    self.postMessage({ error: String(error) })
  }
}
