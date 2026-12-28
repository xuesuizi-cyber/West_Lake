import { Frustum, Matrix4, Sphere, Vector2, Vector3, Source } from 'three'

// The offline ladder ends at the very same photographed plate as the master.
// Keep the root image available while the next visible detail is in flight.
// A changed resolution needs fresh immutable GL storage, not texSubImage2D.
function replace(renderer,entry,level,image){
  const texture=entry.texture
  texture.dispose()
  texture.source=level?new Source(image):entry.base
  texture.needsUpdate=true
  if(level){
    renderer.initTexture(texture)
    image.close()
  }
  entry.level=level
}

const point=new Vector3(),sphere=new Sphere(),instance=new Matrix4()
const clip=new Matrix4(),frustum=new Frustum(),size=new Vector2()
const slots=['map','normalMap','roughnessMap','emissiveMap']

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

export function refinement(renderer,gltf,resources,signal,limit){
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
      const levels=resources.ladder(uri)
      if(levels.length<=1)continue
      if(!entries.has(texture)){
        entries.set(texture,{texture,levels,base:texture.source,span:span(texture),level:0,target:0,
          benefit:slot==='normalMap'?.63:slot==='roughnessMap'?.35:1,
          cost:levels.map(memory),priority:0,failed:false})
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
  const textures=[...entries.values()]
  const upgrades=[]
  for(const entry of textures){
    for(let level=1;level<entry.levels.length;level++){
      const l=entry.levels[level-1]
      upgrades.push({entry,level,from:Math.max(l[2],l[3]),bytes:entry.cost[level]-entry.cost[level-1],score:0})
    }
  }
  let disposed=false,busy=false,next=0,queue=[]
  function plan(camera){
    renderer.getDrawingBufferSize(size)
    const focal=size.y*.5*camera.projectionMatrix.elements[5]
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
    // Upgrade a complete mip at a time. A small retention bonus forms a
    // dead band around each threshold as the camera moves or a leaf sways.
    for(const item of upgrades){
      const {entry,from,level}=item
      item.score=entry.failed?0:entry.priority/from*(level<=entry.level?1.47:1)
    }
    upgrades.sort((a,b)=>b.score-a.score)
    let used=0
    for(const item of upgrades){
      const {score,entry,level,bytes}=item
      if(score<.93)break
      if(entry.target+1===level&&used+bytes<=limit){entry.target=level;used+=bytes}
    }
    // A projection shift cannot evict a map from underneath another upload.
    // Keep the old sharp map until a replacement is needed for the budget.
    let actual=0
    for(const entry of textures)actual+=entry.cost[Math.max(entry.level,entry.target)]-entry.cost[0]
    queue=[]
    for(const {entry,level} of upgrades){
      if(entry.target===level&&entry.level<level)queue.push(entry)
    }
    if(actual>limit){
      const candidates=textures.filter(e=>e.level>e.target).sort((a,b)=>a.priority-b.priority)
      for(const entry of candidates){
        if(actual<=limit)break
        actual-=entry.cost[entry.level]-entry.cost[entry.target]
        replace(renderer,entry,0)
        if(entry.target)queue.push(entry)
      }
    }
  }
  async function refine(entry){
    busy=true
    const level=entry.target
    const [name,bytes]=entry.levels[level]
    const url=(level===entry.levels.length-1?'/views/':'/mips/')+name
    try{
      const data=await resources.read(url,bytes)
      if(disposed||entry.target!==level)return
      const image=await createImageBitmap(data,{colorSpaceConversion:'none',premultiplyAlpha:'none'})
      if(disposed||entry.target!==level){image.close();return}
      replace(renderer,entry,level,image)
    }catch(error){
      if(disposed||signal.aborted)return
      entry.failed=true
      console.warn('Higher mip unavailable:',url,error.message)
    }finally{busy=false}
  }
  return {
    update(camera,time){
      if(time>=next){next=time+.61;plan(camera)}
      if(!busy&&queue.length)refine(queue.shift())
    },
    dispose(){
      disposed=true
      for(const {base,level} of textures)if(level)base.data.close?.()
    }
  }
}
