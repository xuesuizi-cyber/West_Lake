import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions'
import { instance, reorder } from '@gltf-transform/functions'
import { MeshoptEncoder } from 'meshoptimizer'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync, mkdirSync, readdirSync, unlinkSync } from 'node:fs'
import { extname } from 'node:path'
import { segment } from './segment.mjs'

await MeshoptEncoder.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder': MeshoptEncoder})
const out = 'public/views/'
mkdirSync(out, { recursive:true })
const used = new Set()
function asset(bytes, ext) {
  const name = createHash('sha256').update(bytes).digest('hex').slice(0,20) + ext
  if (!used.has(name)) writeFileSync(out + name, bytes)
  used.add(name)
  return name
}
const index = {}
for (const {id} of JSON.parse(readFileSync('src/stories.json'))) {
  const dir = `work/${id}/`
  const doc = await io.read(dir + 'lake.gltf')
  // Rowers share identical base meshes but each needs a separate armature,
  // phase, and waterline. Batch only the static instances.
  const scene=doc.getRoot().listScenes()[0]
  const fleet=scene.listChildren().filter(node=>node.getName().startsWith('Boat_'))
  for(const node of fleet)scene.removeChild(node)
  await doc.transform(instance({min:2}))
  for(const node of fleet)scene.addChild(node)
  await doc.transform(reorder({encoder: MeshoptEncoder,target:'size'}))
  // No quantize() transform and no octahedral filters: retain the master's float attributes.
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.QUANTIZE})
  const { json, resources } = await io.writeJSON(doc, { basename:id })
  segment(json,resources)
  const files={}
  for (const item of [...json.images, ...json.buffers]) {
    if (!item.uri) continue
    const bytes=resources[item.uri]
    item.uri=asset(bytes,extname(item.uri))
    files[item.uri]=bytes.byteLength
  }
  let triangles=0
  for(const node of json.nodes){
    const m=json.meshes[node.mesh]
    if(!m)continue
    const attrs=node.extensions?.EXT_mesh_gpu_instancing?.attributes
    const count=attrs?json.accessors[Object.values(attrs)[0]].count:1
    for (const primitive of m.primitives)triangles+=json.accessors[primitive.indices].count/3*count
    if(!node.name)node.name=m.name
  }
  const original=Number(readFileSync(dir+'triangles'))
  if(triangles!==original)throw new Error(`${id} triangles: ${triangles} / ${original}`)
  const manifest=Buffer.from(JSON.stringify(json))
  const model=asset(manifest,'.gltf')
  files[model]=manifest.length
  const view=JSON.parse(readFileSync(dir+'shots.json'))
  function field(name){
    const bytes=readFileSync(dir+name+'.bin')
    const file=asset(bytes,'.bin')
    files[file]=bytes.length
    return file
  }
  for(const [name,cloth] of Object.entries(view.cloth))cloth.file=field(name)
  if(view.visitors)view.visitors.file=field('visitors')
  if(view.clearance)view.clearance.file=field('clearance')
  index[id]={...view,model,files}
  const physical=json.buffers.filter(b=>b.uri)
  console.log(id,json.meshes.length,'meshes,',triangles,'triangles (1:1),',physical.reduce((n,b)=>n+b.byteLength,0),'geometry bytes over',physical.length,'streams')
}
writeFileSync('src/views.json', JSON.stringify(index,null,2)+'\n')
for (const name of readdirSync(out)) {
  if (/^[a-f0-9]{20}\.(bin|gltf|png|jpg)$/.test(name) && !used.has(name)) unlinkSync(out+name)
}
