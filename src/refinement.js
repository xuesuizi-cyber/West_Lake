import { Frustum, Matrix4, Sphere, Vector2, Vector3, Source, SRGBColorSpace } from 'three'
import { readResource } from './assets.js'
import { decodeSky } from './skies.js'
import packed from './textureKtx.json' with {type:'json'}

// The offline ladder ends at the very same photographed plate as the master.
// Keep the root image available while the next visible detail is in flight.
// A changed resolution needs fresh immutable GL storage, not texSubImage2D.
function replace(renderer,entry,level,image){
  const {texture,base}=entry
  const compressed=image?.isCompressedTexture===true
  // Preserve glTF texture identity, UV transforms and all material/shader
  // references, including those installed after the glTF was parsed.
  texture.dispose()
  texture.source=compressed?image.source:level?new Source(image):base.source
  texture.format=compressed?image.format:base.format
  texture.mipmaps=compressed?image.mipmaps:base.mipmaps
  texture.generateMipmaps=compressed?false:base.generateMipmaps
  texture.isCompressedTexture=compressed
  texture.needsUpdate=true
  if(level){
    renderer.initTexture(texture)
    image.close?.()
  }
  entry.level=level
  entry.resident=entry.cost[level]
}

const point=new Vector3(),sphere=new Sphere(),instance=new Matrix4()
const clip=new Matrix4(),frustum=new Frustum(),size=new Vector2()
const slots=['map','normalMap','roughnessMap','metalnessMap','aoMap','emissiveMap']

// Texel demand is proportional to focal length divided by camera-to-surface
// distance. For repeating masonry, evaluate the actual stone positions: a
// single Landscape primitive can stretch from Yingbo to Kuahong Bridge.
function samples(geometry){
  const {position}=geometry.attributes
  const count=Math.min(3072,position.count)
  const samples=new Float32Array(count*3)
  for(let i=0;i<count;i++)point.fromBufferAttribute(position,Math.floor(i*position.count/count)).toArray(samples,3*i)
  return samples
}

function demand(mesh,locations,eye){
  if(mesh.isInstancedMesh){
    let nearest=Infinity
    const r=mesh.geometry.boundingSphere.radius
    for(let i=0;i<mesh.count;i++){
      mesh.getMatrixAt(i,instance)
      instance.premultiply(mesh.matrixWorld)
      sphere.copy(mesh.geometry.boundingSphere).applyMatrix4(instance)
      const d=eye.distanceTo(sphere.center)-sphere.radius
      if(d<nearest&&frustum.intersectsSphere(sphere))nearest=Math.max(.15*r,d)
    }
    return nearest
  }
  sphere.copy(mesh.geometry.boundingSphere).applyMatrix4(mesh.matrixWorld)
  if(!frustum.intersectsSphere(sphere))return Infinity
  if(!locations)return Math.max(.23*sphere.radius,eye.distanceTo(sphere.center)-sphere.radius)
  let distance=Infinity
  for(let i=0;i<locations.length;i+=3){
    point.fromArray(locations,i).applyMatrix4(mesh.matrixWorld)
    const d=point.distanceToSquared(eye)
    if(d<distance&&frustum.containsPoint(point))distance=d
  }
  return Math.sqrt(distance)
}

// Approximate subject or tile span, in metres per UV repeat. Paired diffuse,
// roughness and normal maps share UVs, but not the same contrast threshold.
function span(texture){
  const name=texture.name
  if(name.startsWith('HSR'))return 4.1
  if(name.endsWith('-face'))return 1.38
  if(name.endsWith('-eye'))return .16
  if(name.startsWith('woodland'))return 87
  if(/^cloth|^ramie|^damask/.test(name))return .32
  if(/^wood/.test(name))return .5
  if(/^canopy/.test(name))return 4.8
  if(/^lotus/.test(name))return .83
  if(/^tile|^sudi|^moon_|^jingci/.test(name))return 3.48
  return 2.12
}

function memory(level){return Math.ceil(level[2]*level[3]*16/3)}

function retryLater(item){
  item.failures=Math.min(5,(item.failures||0)+1)
  item.retryAt=performance.now()+2000*2**item.failures
}

export function refinement(renderer,gltf,resources,signal,settings,photo,view){
  const lifetime=new AbortController()
  const stop=()=>lifetime.abort()
  signal.addEventListener('abort',stop,{once:true})
  if(signal.aborted)stop()
  const active=lifetime.signal
  const extensions=renderer.extensions
  const basis=typeof Worker!=='undefined'&&typeof WebAssembly!=='undefined'&&(
    extensions.has('WEBGL_compressed_texture_astc')||extensions.has('WEBGL_compressed_texture_etc')||
    extensions.has('EXT_texture_compression_bptc')||extensions.has('WEBGL_compressed_texture_s3tc_srgb'))
  const maxSize=renderer.capabilities.maxTextureSize
  const skyLevels=resources.ladder(view.sky)
  const sky={level:0,retryAt:0}
  const skyTargets=[2048,2048,4096,4096].map(width=>
    skyLevels.findLastIndex(row=>row[2]<=Math.min(maxSize,width)))
  const {json,associations}=gltf.parser
  const entries=new Map(),draws=[]
  gltf.scene.traverse(mesh=>{
    if(!mesh.isMesh)return
    const material=mesh.material,bindings=[]
    for(const slot of slots){
      const texture=material[slot]
      if(!texture)continue
      const reference=associations.get(texture)
      if(reference?.textures===undefined)continue
      const uri=json.images[json.textures[reference.textures].source].uri
      if(!entries.has(texture)){
        const levels=resources.ladder(uri.slice(uri.lastIndexOf('/')+1))
        if(!levels||levels.length<=1)continue
        const {source,format,mipmaps,generateMipmaps}=texture
        const variants=levels.map(([name])=>basis&&texture.colorSpace===SRGBColorSpace&&packed[name])
        const cost=levels.map(memory)
        entries.set(texture,{texture,levels,variants,base:{source,format,mipmaps,generateMipmaps},
          span:span(texture),level:0,target:0,resident:cost[0],cost,priority:0,
          benefit:slot==='normalMap'?.72:['roughnessMap','metalnessMap','aoMap'].includes(slot)?.45:1})
      }
      const binding=entries.get(texture)
      if(!bindings.includes(binding))bindings.push(binding)
    }
    if(!bindings.length)return
    const geometry=mesh.geometry
    if(!geometry.boundingSphere)geometry.computeBoundingSphere()
    const locations=!mesh.isInstancedMesh&&geometry.boundingSphere.radius>9?samples(geometry):null
    draws.push({mesh,locations,bindings})
  })
  const textures=[...entries.values()],upgrades=[]
  for(const entry of textures){
    for(let level=1;level<entry.levels.length;level++){
      const [, ,width,height]=entry.levels[level]
      if(Math.max(width,height)>maxSize)break
      const previous=entry.levels[level-1]
      upgrades.push({entry,level,from:Math.max(previous[2],previous[3]),score:0})
    }
  }
  let busy=false,next=0,decoder,basisRetry=0,completed=0,inFlight
  const queue=[]
  function plan(camera){
    renderer.getDrawingBufferSize(size)
    const focal=size.y*.5*camera.projectionMatrix.elements[5]
    const now=performance.now(),limit=settings.textureMiB*1048576
    const ultra=settings.tier===3&&!settings.moving
    frustum.setFromProjectionMatrix(clip.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse),camera.coordinateSystem,camera.reversedDepth)
    for(const entry of textures)entry.priority=entry.target=0
    for(const {mesh,locations,bindings} of draws){
      let visible=true
      for(let parent=mesh;parent;parent=parent.parent)if(!parent.visible){visible=false;break}
      if(!visible)continue
      const distance=demand(mesh,locations,camera.position)
      if(!Number.isFinite(distance))continue
      const pixels=focal/Math.max(.09,distance)
      for(const entry of bindings)entry.priority=Math.max(entry.priority,pixels*entry.span*entry.benefit)
    }
    // Rank by projected texels. At rest ultra fills spare budget with
    // originals, after visible detail; it never settles for a lossy master.
    for(const item of upgrades){
      const {entry,from,level}=item
      const row=entry.levels[level],last=level===entry.levels.length-1
      const demand=entry.priority/from
      item.variant=now>=basisRetry&&!(item.packedRetry>now)&&
        !(last&&(ultra||demand>=1.45))&&entry.variants[level]
      // Budget the largest supported transcode (ASTC/BC7, 16 bytes per
      // 4x4 block). Also account for block padding on the final tiny mips.
      entry.cost[level]=item.variant?Math.ceil(memory(row)/4)+32:memory(row)
      item.score=item.retryAt>now?0:demand*(level<=entry.level?1.35:1)
    }
    upgrades.sort((a,b)=>b.score-a.score||a.level-b.level)
    let used=0
    for(const item of upgrades){
      const {score,entry,level}=item
      if(score<=0||(!ultra&&score<(settings.moving?.98:.77)))break
      const bytes=entry.cost[level]-entry.cost[level-1]
      if(entry.target+1===level&&used+bytes<=limit){entry.target=level;used+=bytes}
    }
    // Keep already-sharp maps until a higher priority surface needs space.
    // Never re-fetch a resident original merely to compress it in motion.
    let actual=0
    queue.length=0
    for(const entry of textures)actual+=Math.max(entry.resident,entry.cost[entry.target])-entry.cost[0]
    if(actual>limit){
      const candidates=textures.filter(e=>e.resident>e.cost[e.target]).sort((a,b)=>a.priority-b.priority)
      for(const entry of candidates){
        if(actual<=limit)break
        actual-=entry.resident-entry.cost[entry.target]
        replace(renderer,entry,0)
      }
    }
    for(const item of upgrades){
      const {entry,level,variant}=item
      if(entry.target!==level||item===inFlight)continue
      if(entry.level<level||(!variant&&entry.level===level&&entry.texture.isCompressedTexture&&level===entry.levels.length-1))queue.push(item)
    }
  }
  async function refine(item){
    busy=true
    inFlight=item
    const {entry,level,variant}=item
    const [name,bytes]=variant||entry.levels[level]
    const url=(variant?'/ktx/':level===entry.levels.length-1?'/views/':'/mips/')+name
    try{
      const data=await readResource(url,bytes,active,{retries:2,asBuffer:!!variant,stats:settings.stats})
      if(active.aborted||entry.target!==level)return
      let image
      if(variant){
        const {basisDecoder}=await import('./textureBasis.js')
        if(active.aborted||entry.target!==level)return
        decoder??=basisDecoder(renderer)
        image=await decoder.parse(data,active)
      }else{
        image=await createImageBitmap(data,{colorSpaceConversion:'none',premultiplyAlpha:'none'})
      }
      if(active.aborted||entry.target!==level||variant!==item.variant){image.close?.();return}
      replace(renderer,entry,level,image)
      item.failures=0
      completed++
    }catch(error){
      if(active.aborted)return
      if(variant){
        item.packedRetry=performance.now()+60000
        if(decoder){
          decoder.dispose()
          decoder=undefined
          basisRetry=item.packedRetry
        }
      }else retryLater(item)
      next=0
      console.warn('Higher mip unavailable:',url,error.message)
    }finally{inFlight=undefined;busy=false}
  }
  async function refineSky(level){
    busy=true
    const [name,bytes]=skyLevels[level]
    const url=level===skyLevels.length-1?__art__[view.sky]:'/mips/'+name
    try{
      const data=await readResource(url,bytes,active,{retries:2,stats:settings.stats})
      const result=await decodeSky(data,active)
      if(active.aborted)return
      photo.replace(result)
      sky.level=level
      sky.failures=0
    }catch(error){
      if(active.aborted)return
      retryLater(sky)
      console.warn('Higher sky mip unavailable:',url,error.message)
    }finally{busy=false}
  }
  return {
    get pending(){return busy||queue.length>0},
    get stats(){
      let compressed=0,bytes=0
      for(const entry of textures){
        if(entry.texture.isCompressedTexture)compressed++
        bytes+=entry.resident-entry.cost[0]
      }
      return {bytes,compressed,skyWidth:skyLevels[sky.level][2]}
    },
    update(camera,time){
      if(active.aborted)return
      if(time>=next){next=time+(settings.moving?.32:.76);plan(camera)}
      if(busy)return
      // Full 4K HDR also generates a 1024px-face PMREM and its scratch
      // targets. Stay at 2K on memory-constrained devices, not on desktop.
      const target=skyTargets[settings.tier]
      if(target>sky.level&&performance.now()>=sky.retryAt&&(!queue.length||completed>=3)){
        refineSky(target)
      }else if(queue.length)refine(queue.shift())
    },
    dispose(){
      signal.removeEventListener('abort',stop)
      stop()
      decoder?.dispose()
      for(const {base,level} of textures)if(level)base.source.data.close?.()
    }
  }
}
