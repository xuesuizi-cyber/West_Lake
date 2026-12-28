import { LoadingManager, RGBAFormat, SRGBColorSpace } from 'three'
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js'
import wrapper from 'three/addons/libs/basis/basis_transcoder.js?url'
import wasm from 'three/addons/libs/basis/basis_transcoder.wasm?url'

// Vite fingerprints both halves independently. Don't hand the scene's blob
// URL resolver to Three: those URLs have already been released after glTF.
export function basisDecoder(renderer) {
  const manager = new LoadingManager().setURLModifier(url => url.endsWith('.wasm') ? wasm : wrapper)
  const loader = new KTX2Loader(manager).setWorkerLimit(1).detectSupport(renderer)
  // Both ETC1 and PVRTC lack a portable sRGB target in Three WebGL.
  loader.workerConfig.etc1Supported = loader.workerConfig.pvrtcSupported = false
  loader.workerConfig.dxtSupported &&= renderer.extensions.has('WEBGL_compressed_texture_s3tc_srgb')
  let pending
  return {
    async parse(buffer, signal) {
      // A CSP-blocked worker may never post a message back to WorkerPool.
      let timeout, abort
      const cancelled = new Promise((_, reject) => {
        abort = () => reject(signal.reason)
        signal.addEventListener('abort', abort, { once: true })
        timeout = setTimeout(() => reject(new Error('Basis worker timeout')), 15000)
      })
      try {
        pending ??= loader.init()
        await Promise.race([pending, cancelled])
        signal.throwIfAborted()
        const result = new Promise((resolve, reject) => loader.parse(buffer, resolve, reject))
        const texture = await Promise.race([result, cancelled])
        if (texture.format === RGBAFormat || texture.colorSpace !== SRGBColorSpace) {
          throw new Error('No compressed sRGB target')
        }
        return texture
      } finally {
        clearTimeout(timeout)
        signal.removeEventListener('abort', abort)
      }
    },
    dispose() {
      if (pending) pending.then(() => loader.dispose(), () => loader.dispose())
    }
  }
}
