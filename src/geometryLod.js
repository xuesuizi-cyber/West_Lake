import { BufferAttribute, BufferGeometry, Frustum, Matrix4, Sphere, Vector2, Vector3 } from 'three'

const MiB=1048576
const budgets=[48,96,180,384],minimum=[145,72,24,0]
const names={POSITION:'position',NORMAL:'normal',TEXCOORD_0:'uv',TEXCOORD_1:'uv1',TEXCOORD_2:'uv2',TEXCOORD_3:'uv3',COLOR_0:'color',TANGENT:'tangent',JOINTS_0:'skinIndex',WEIGHTS_0:'skinWeight'}
function retire(){this.array=null}

// Base attributes stay registered with WebGL for the lifetime of the scene.
// In particular, restoring a base never re-uploads its retired CPU arrays.
export function geometryLod(model,renderer,signal,readResource,forest){
  const {streams,ranges,pages}=model.parser.json.asset.extras.lod
  const groups=new Map(),cache=new Map(),queue=[]
  const stats={pages:0,resident:0,bytes:0,queued:0,loaded:0,evicted:0,failed:0}
  model.scene.traverse(mesh=>{
    if(!mesh.isMesh||mesh.isSkinnedMesh)return
    const base=mesh.geometry,id=base.userData.lod
    if(id===undefined)return
    if(!base.boundingSphere)base.computeBoundingSphere()
    let group=groups.get(id)
    if(!group){
      const page=pages[id].map(i=>ranges[i])
      const bytes=page.reduce((sum,r)=>sum+r[3]*r[4],0)
      // GLTFLoader creates attributes asynchronously; JSON order, not the
      // insertion order of geometry.attributes, defines each packed stream.
      group={page,bytes,items:[],score:0,high:null,wanted:false,last:0,retry:0}
      groups.set(id,group)
    }
    group.items.push({mesh,base})
  })
  stats.pages=groups.size
  for(const mesh of model.parser.json.meshes)for(const p of mesh.primitives){
    const group=groups.get(p.extras?.lod)
    if(group&&!group.names)group.names=Object.keys(p.attributes).map(k=>names[k]??k.toLowerCase())
  }
  const sphere=new Sphere(),local=new Matrix4(),size=new Vector2(),direction=new Vector3(),delta=new Vector3()
  const projection=new Matrix4(),frustum=new Frustum(),instanceDistances=new Map()
  let active,worker,ready,disposed=false,next=0,previousTier,cacheBytes=0,lastWork=0
  function rank(camera,weight){
    camera.updateWorldMatrix(true,false)
    camera.getWorldDirection(direction)
    const focal=.5*size.y*camera.projectionMatrix.elements[5]
    frustum.setFromProjectionMatrix(projection.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse),camera.coordinateSystem,camera.reversedDepth)
    instanceDistances.clear()
    for(const group of groups.values())for(const {mesh,base} of group.items){
      let node=mesh
      while(node&&node.visible)node=node.parent
      if(node&&weight===1)continue
      let pixels,center
      if(mesh.isInstancedMesh){
        // Visibility compacts this shared matrix array each frame. Sample
        // the current prefix only, without mutating any instance state.
        const attr=mesh.instanceMatrix
        let scale=instanceDistances.get(attr)
        if(scale===undefined){
          scale=0
          for(let i=0;i<mesh.count;i++){
            local.fromArray(attr.array,i*16).premultiply(mesh.matrixWorld)
            delta.setFromMatrixPosition(local).sub(camera.position)
            const depth=delta.dot(direction),distance=Math.max(.01,delta.length())
            const facing=Math.max(0,depth/distance)
            scale=Math.max(scale,local.getMaxScaleOnAxis()*facing/distance)
          }
          instanceDistances.set(attr,scale)
        }
        pixels=focal*base.boundingSphere.radius*scale;center=.75
      }else{
        sphere.copy(base.boundingSphere).applyMatrix4(mesh.matrixWorld)
        const direct=frustum.intersectsSphere(sphere)
        if(!direct){sphere.center.y*=-1;if(!frustum.intersectsSphere(sphere))continue}
        delta.copy(sphere.center).sub(camera.position)
        const distance=Math.max(.01,delta.length())
        pixels=focal*sphere.radius/distance
        center=(direct?1:.48)*(.35+.65*Math.max(0,delta.dot(direction)/distance))
      }
      // Saturate large terrain cells so they do not starve close-up figures.
      const score=Math.min(size.y,pixels)*center*weight
      if(score>group.score)group.score=score
    }
  }
  function swap(group,geometry){
    for(const {mesh,base} of group.items){
      mesh.geometry=geometry??base
      if(!disposed)forest.swap(mesh,geometry)
      if(mesh.castShadow)renderer.shadowMap.needsUpdate=true
    }
    group.high=geometry
  }
  function evict(group){
    group.high.dispose();swap(group,null)
    stats.bytes-=group.bytes;stats.resident--;stats.evicted++
  }
  function select(camera,time,tier,ahead){
    for(const group of groups.values()){group.score=0;group.wanted=false}
    renderer.getDrawingBufferSize(size)
    rank(camera,1)
    if(ahead)rank(ahead,.36)
    const limit=budgets[tier]*MiB
    queue.length=0
    for(const group of groups.values()){
      if(group.score>minimum[tier]*(group.high ? .72 : 1)){
        group.last=time
        queue.push(group)
      }
    }
    queue.sort((a,b)=>b.score*(b.high?1.16:1)-a.score*(a.high?1.16:1))
    let planned=0,pending=0
    for(const group of queue){
      if(planned+group.bytes>limit)continue
      planned+=group.bytes;group.wanted=true
      if(!group.high&&group!==active?.group&&group!==ready?.group&&time>=group.retry)queue[pending++]=group
    }
    // Prefer adjacent primitives that live in the same archive, within an
    // octave of projected size. Otherwise a pan across many small materials
    // can repeatedly cycle through more archives than the Blob cache holds.
    queue.length=pending;stats.queued=pending
    for(const group of queue){
      group.bucket=Math.floor(Math.log2(group.score))
      group.cached=cache.has(group.page[1][0])
    }
    queue.sort((a,b)=>b.bucket-a.bucket||b.cached-a.cached||a.page[1][0]-b.page[1][0]||b.score-a.score)
    if(active&&!active.group.wanted)active.request.abort()
    // Retain recently departed details across tiny camera oscillations, but
    // never at the expense of a selected page or a reduced device budget.
    for(const group of groups.values())if(group.high&&!group.wanted){
      if(time-group.last<2&&planned+group.bytes<=limit)planned+=group.bytes
      else evict(group)
    }
  }
  async function archive(index,abort){
    const [url,bytes]=streams[index]
    let blob=cache.get(index)
    if(blob)cache.delete(index)
    else{
      blob=await readResource(url,bytes,abort,{priority:'low'})
      abort.throwIfAborted()
      cacheBytes+=bytes
    }
    cache.set(index,blob)
    while(cacheBytes>36*MiB){
      const oldest=cache.keys().next().value
      cacheBytes-=streams[oldest][1];cache.delete(oldest)
    }
    return blob
  }
  function failed(error){
    if(!active)return
    if(!active.request.signal.aborted&&!disposed){
      stats.failed++;active.group.retry=next+15
      console.warn('Geometry detail unavailable; keeping base',error)
    }
    active=null
  }
  async function start(group){
    const request=new AbortController()
    active={group,request}
    try{
      const parts=[]
      for(const [index,offset,length,count,stride,filter] of group.page){
        const source=await archive(index,request.signal)
        request.signal.throwIfAborted()
        parts.push([source.slice(offset,offset+length),count,stride,filter])
      }
      if(!worker){
        worker=new Worker(new URL('./geometryPage.js',import.meta.url),{type:'module'})
        worker.onmessage=({data})=>{
          if(disposed)return
          if(data.error)return failed(data.error)
          if(!active.request.signal.aborted)ready={group:active.group,buffers:data}
          active=null
        }
        worker.onerror=worker.onmessageerror=event=>{
          worker.terminate();worker=null;failed(event.message)
        }
      }
      worker.postMessage(parts)
    }catch(error){failed(error)}
  }
  function install({group,buffers}){
    if(!group.wanted)return
    const geometry=new BufferGeometry(),base=group.items[0].base
    const Index=group.page[0][4]===2?Uint16Array:Uint32Array
    geometry.setIndex(new BufferAttribute(new Index(buffers[0]),1).onUpload(retire))
    for(let i=1;i<buffers.length;i++){
      const attribute=new BufferAttribute(new Float32Array(buffers[i]),group.page[i][4]/4)
      geometry.setAttribute(group.names[i-1],attribute.onUpload(retire))
    }
    geometry.boundingBox=base.boundingBox;geometry.boundingSphere=base.boundingSphere
    geometry.userData=base.userData
    swap(group,geometry)
    stats.resident++;stats.loaded++;stats.bytes+=group.bytes
  }
  function dispose(){
    if(disposed)return
    disposed=true;signal.removeEventListener('abort',dispose)
    active?.request.abort();worker?.terminate();ready=null
    for(const group of groups.values())if(group.high)evict(group)
    groups.clear();cache.clear();queue.length=0;instanceDistances.clear()
  }
  signal.addEventListener('abort',dispose,{once:true})
  function update(camera,time,tier,ahead){
    if(disposed)return
    if(time>=next||tier!==previousTier){
      select(camera,time,tier,ahead);previousTier=tier;next=time+.18
    }
    if(ready){install(ready);ready=null}
    if(active||queue.length){
      lastWork=time
      if(!active){start(queue.shift());stats.queued=queue.length}
    }else if(worker&&time-lastWork>3){
      // Release the WASM high-water mark after the camera settles.
      worker.terminate();worker=null;cache.clear();cacheBytes=0
    }
  }
  return {update,dispose,stats,get pending(){return !!(ready||active||queue.length)}}
}
