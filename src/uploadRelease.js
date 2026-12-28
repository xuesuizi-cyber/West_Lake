import { StaticDrawUsage } from 'three'

// WebGLAttributes caches one GPU buffer per attribute (per data object
// for interleaved attributes), not per geometry or underlying ArrayBuffer.
function buffer(attribute) {
  return attribute.isInterleavedBufferAttribute ? attribute.data : attribute
}

function retire(attribute) {
  const previous = attribute.onUploadCallback
  attribute.onUpload(function () {
    previous.call(this)
    this.array = null
    this.onUpload(previous)
  })
}

// Install once, after CPU consumers have prepared the scene and before any
// pass draws it. A lost context requires a fresh model, not a second upload.
export function releaseAfterUpload(model) {
  const candidates = new Set(), keep = new Set()
  model.traverse(mesh => {
    const geometry = mesh.geometry
    if (!geometry) return
    // An invisible primitive can share positions with one drawn immediately.
    // Both culling and render-list sorting may need its sphere much later.
    if (!geometry.boundingSphere) geometry.computeBoundingSphere()
    const { attributes, index } = geometry
    if (index) candidates.add(buffer(index))
    for (const name in attributes) candidates.add(buffer(attributes[name]))

    // eraCast.tether rewrites this position even though its glTF usage is static.
    if (mesh.name.endsWith('_line')) keep.add(buffer(attributes.position))
    if (mesh.instanceMatrix) keep.add(buffer(mesh.instanceMatrix))
    if (mesh.isSkinnedMesh) {
      for (const name of ['position', 'skinIndex', 'skinWeight']) keep.add(buffer(attributes[name]))
    }
    // Three synthesizes wireframe indices on the CPU after vertex upload.
    const material = mesh.material
    if (Array.isArray(material) ? material.some(m => m.wireframe) : material.wireframe) {
      keep.add(buffer(index || attributes.position))
    }
  })
  for (const attribute of candidates) {
    if (attribute.usage === StaticDrawUsage && !keep.has(attribute)) retire(attribute)
  }
}
