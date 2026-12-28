import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync, mkdirSync, existsSync, unlinkSync } from 'node:fs'
import { MeshoptDecoder as decoder, MeshoptEncoder as encoder, MeshoptSimplifier as simplify } from 'meshoptimizer'

await Promise.all([decoder.ready,encoder.ready,simplify.ready])
const extension='EXT_meshopt_compression', MiB=1048576
const output=new URL('../public/lod/',import.meta.url), input=new URL('../public/views/',import.meta.url)
const views=JSON.parse(readFileSync(new URL('../src/views.json',import.meta.url)))
mkdirSync(output,{recursive:true})
const hash=bytes=>createHash('sha256').update(bytes).digest('hex').slice(0,20)
function save(bytes,suffix,files){
  const name=hash(bytes)+suffix
  if(!files[name])writeFileSync(new URL(name,output),bytes)
  files[name]=bytes.length
  return name
}
const align=n=>(n+3)&~3
const bytesOf=a=>new Uint8Array(a.buffer,a.byteOffset,a.byteLength)
const width={SCALAR:1,VEC2:2,VEC3:3,VEC4:4}
const types={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}

// Partition by triangle centroid, never by cutting a triangle. The same
// source vertex can occur in adjacent cells. Lock their open borders so a
// refined cell can meet an unrefined neighbour without opening a crack.
function partition(indices,positions,axis,min,span,divisions){
  const cells=Array.from({length:divisions},()=>[])
  for(let i=0;i<indices.length;i+=3){
    const a=indices[i],b=indices[i+1],c=indices[i+2]
    const center=(positions[3*a+axis]+positions[3*b+axis]+positions[3*c+axis])/3
    const k=Math.max(0,Math.min(divisions-1,Math.floor(divisions*(center-min)/span)))
    cells[k].push(a,b,c)
  }
  const pieces=cells.filter(cell=>cell.length).map(cell=>new Uint32Array(cell))
  const owner=new Uint8Array(positions.length/3),border=new Float32Array(owner.length)
  const same=simplify.generatePositionRemap(positions,3)
  for(const [n,cell] of pieces.entries())for(const i of cell){
    const key=same[i]
    if(owner[key]&&owner[key]!==n+1)border[key]=1
    owner[key]=n+1
  }
  for(let i=0;i<border.length;i++)border[i]=border[same[i]]
  return {pieces,border}
}

function compact(indices,attributes){
  const [remap,count]=simplify.compactMesh(indices)
  const result={}
  for(const [key,values] of Object.entries(attributes)){
    const stride=values.length/(attributes.POSITION.length/3), data=new Float32Array(count*stride)
    for(let j=0;j<remap.length;j++){
      const to=remap[j]
      if(to===0xffffffff)continue
      for(let k=0;k<stride;k++)data[to*stride+k]=values[j*stride+k]
    }
    result[key]=data
  }
  return {indices:count<65535?new Uint16Array(indices):indices,attributes:result}
}

// A primitive can be thousands of mortared slabs, roof tiles or leaves. A
// global triangle budget says nothing about whether each surface survived.
// Join charts by position for this audit only; never weld vertex attributes.
function components(indices,same,locks,fine){
  const roots=same.slice()
  function root(i){
    while(roots[i]!==i){roots[i]=roots[roots[i]];i=roots[i]}
    return i
  }
  for(let i=0;i<indices.length;i+=3){
    const a=root(indices[i])
    roots[root(indices[i+1])]=a
    roots[root(indices[i+2])]=a
  }
  const sizes=new Uint32Array(roots.length)
  for(const v of indices)sizes[root(v)]++
  let count=0
  const tiny=fine?6:36
  for(let i=0;i<sizes.length;i++)if(sizes[i])sizes[i]=sizes[i]<=tiny?0:++count
  for(let i=0;i<roots.length;i++)roots[i]=root(i)
  for(let i=0;i<roots.length;i++){
    roots[i]=sizes[roots[i]]
    if(!roots[i])locks[i]|=1
  }
  return {roots,count,fine}
}

// Compare surface area facing each of ±X, ±Y, ±Z independently. A hull
// missing one side or a roof missing its underside can still have nearly
// the same silhouette. Restore affected islands, not the whole primitive.
function preserveCoverage(indices,low,pos,{roots,count,fine}){
  function areas(list){
    const area=new Float64Array(6*(count+1))
    for(let i=0;i<list.length;i+=3){
      const id=roots[list[i]]
      if(!id)continue
      const a=3*list[i],b=3*list[i+1],c=3*list[i+2]
      const x=pos[b]-pos[a],y=pos[b+1]-pos[a+1],z=pos[b+2]-pos[a+2]
      const u=pos[c]-pos[a],v=pos[c+1]-pos[a+1],w=pos[c+2]-pos[a+2]
      const nx=y*w-z*v,ny=z*u-x*w,nz=x*v-y*u
      area[6*id+(nx<0?1:0)]+=Math.abs(nx)
      area[6*id+(ny<0?3:2)]+=Math.abs(ny)
      area[6*id+(nz<0?5:4)]+=Math.abs(nz)
    }
    return area
  }
  const before=areas(indices),after=areas(low),restore=new Uint8Array(count+1)
  for(let id=1;id<=count;id++){
    let sum=0
    for(let k=6*id;k<6*id+6;k++)sum+=before[k]
    if(fine&&sum<.002){
      let coarse=0
      for(let k=6*id;k<6*id+6;k++)coarse+=after[k]
      if(coarse<.55*sum)restore[id]=1
    }else for(let k=6*id;k<6*id+6;k++){
      if(Math.abs(before[k]-after[k])>.16*before[k]+.005*sum)restore[id]=1
    }
  }
  // Tiny islands were locked. Use their source triangles explicitly, even
  // when the simplifier discarded a degenerate triangle on an open seam.
  restore[0]=1
  let length=0
  for(const i of indices)length+=restore[roots[i]]
  for(const i of low)length+=1-restore[roots[i]]
  if(length>indices.length*.88)return null
  const result=new Uint32Array(length)
  let n=0
  for(const i of indices)if(restore[roots[i]])result[n++]=i
  for(const i of low)if(!restore[roots[i]])result[n++]=i
  return result
}

function reduce(indices,attrs,border){
  const {POSITION:pos,_GESTURE:joint,_WEFT:weft,_EXPRESSION:expression}=attrs
  const vertices=pos.length/3, locks=new Uint8Array(vertices)
  if(border)locks.set(border)
  // Preserve the actor pose marker (vertex zero), joint-pair boundaries and
  // shader activation probes, not just the values on the surviving vertices.
  if(joint){
    locks[0]=1
    const pair=x=>(x<0?-1-x:x)>>8
    for(let i=0;i<indices.length;i+=3){
      const a=indices[i],b=indices[i+1],c=indices[i+2]
      if(pair(joint[a])!==pair(joint[b])||pair(joint[b])!==pair(joint[c]))locks[a]=locks[b]=locks[c]=1
    }
  }
  if(weft){const i=weft.findIndex(x=>x>=0);if(i>=0)locks[Math.floor(i*vertices/weft.length)]=1}
  if(expression){const i=expression.findIndex(x=>x!==0);if(i>=0)locks[Math.floor(i*vertices/expression.length)]=1}
  const flags=['Permissive','PreserveFolds']
  const uv=attrs.TEXCOORD_0,normal=attrs.NORMAL
  const same=simplify.generatePositionRemap(pos,3)
  const fine=(joint||expression)&&simplify.getScale(pos,3)<1
  const islands=components(indices,same,locks,fine)
  if(!islands.count)return null
  for(let i=0;i<vertices;i++){
    const j=same[i]
    if(i===j)continue
    if(uv&&(uv[i*2]!==uv[j*2]||uv[i*2+1]!==uv[j*2+1])){locks[i]|=2;locks[j]|=2}
    const cosine=normal[3*i]*normal[3*j]+normal[3*i+1]*normal[3*j+1]+normal[3*i+2]*normal[3*j+2]
    if(!fine&&cosine<.65){locks[i]|=2;locks[j]|=2}
  }
  const ratio=vertices>100000 ? .035 : joint||weft||expression ? .105 : .08
  const target=Math.max(36,3*Math.floor(indices.length*ratio/3))
  if(target>=indices.length)return null
  const [candidate]=simplify.simplifyWithAttributes(indices,pos,3,normal,3,[.006,.006,.006],locks,target,.009,flags)
  if(!candidate.length||candidate.length>indices.length*.88)return null
  const low=preserveCoverage(indices,candidate,pos,islands)
  if(!low)return null
  const result=compact(low,attrs)
  // Compaction numbers vertices by first use, not by the old accessor order.
  if(joint&&Math.sign(result.attributes._GESTURE[0])!==Math.sign(joint[0]))return null
  if(expression&&expression.some(x=>x!==0)&&!result.attributes._EXPRESSION.some(x=>x!==0))return null
  if(weft&&weft.some(x=>x>=0)&&!result.attributes._WEFT.some(x=>x>=0))return null
  return result
}

function bounds(pos){
  const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity]
  for(let i=0;i<pos.length;i+=3)for(let k=0;k<3;k++){
    min[k]=Math.min(min[k],pos[i+k]);max[k]=Math.max(max[k],pos[i+k])
  }
  return {min,max}
}

function compile({model}){
  const source=JSON.parse(readFileSync(new URL(model,input)))
  const original=source.buffers.map(b=>b.uri&&readFileSync(new URL(b.uri,input)))
  const gltf=structuredClone(source),files={},detail={}
  const streams=[],ranges=[],pages=[]
  gltf.asset.extras={...gltf.asset.extras,lod:{streams,ranges,pages}}
  const originalIds=source.buffers.map(b=>b.uri&&streams.push(['/views/'+b.uri,b.byteLength])-1)
  let indexSize=0,indexParts=[],indexStream
  function flushIndices(){
    if(!indexSize)return
    streams[indexStream]=['/lod/'+save(Buffer.concat(indexParts),'.bin',detail),indexSize]
    indexSize=0;indexParts=[]
  }
  const viewCache=new Map(),decoded=new Map(),pass=new Map(),dedup=new Map(),packedViews=new Map()
  gltf.accessors=[];gltf.bufferViews=[];gltf.buffers=[{byteLength:0,extensions:{[extension]:{fallback:true}}}]
  let parts=[],size=0
  function flush(){
    if(!size)return
    const uri=save(Buffer.concat(parts),'.bin',files)
    gltf.buffers.push({uri,byteLength:size});parts=[];size=0
  }
  function addView(bytes,view,range){
    if(size+bytes.length>6*MiB)flush()
    const fallback=gltf.buffers[0]
    const ext={...range,buffer:gltf.buffers.length,byteOffset:size,byteLength:bytes.length}
    const id=gltf.bufferViews.push({...view,buffer:0,byteOffset:fallback.byteLength,extensions:{...view.extensions,[extension]:ext}})-1
    fallback.byteLength+=align(view.byteLength)
    parts.push(bytes,Buffer.alloc(align(bytes.length)-bytes.length));size+=align(bytes.length)
    return id
  }
  function copyView(i){
    if(viewCache.has(i))return viewCache.get(i)
    const view=source.bufferViews[i],e=view.extensions?.[extension]??view
    const data=original[e.buffer].subarray(e.byteOffset||0,(e.byteOffset||0)+e.byteLength)
    let id
    if(view.extensions?.[extension])id=addView(data,view,e)
    else{
      flush();id=gltf.bufferViews.push({...view,buffer:gltf.buffers.length,byteOffset:0})-1
      gltf.buffers.push({uri:save(data,'.bin',files),byteLength:data.length})
    }
    viewCache.set(i,id);return id
  }
  function read(i){
    const a=source.accessors[i],view=source.bufferViews[a.bufferView],r=view.extensions[extension]
    let data=decoded.get(a.bufferView)
    if(!data){
      data=new Uint8Array(view.byteLength)
      decoder.decodeGltfBuffer(data,r.count,r.byteStride,original[r.buffer].subarray(r.byteOffset||0,(r.byteOffset||0)+r.byteLength),r.mode,r.filter)
      // The glTF exporter packs every index accessor of one type together.
      if(r.mode==='TRIANGLES')decoded.set(a.bufferView,data)
    }
    return new types[a.componentType](data.buffer,a.byteOffset||0,a.count*width[a.type])
  }
  function put(i,array,key,filter=false,box){
    const a=source.accessors[i],count=array.length/width[a.type],stride=array.byteLength/count
    const index=key==='indices',mode=index?'TRIANGLES':'ATTRIBUTES'
    const normal=filter&&key==='NORMAL'
    let packed
    if(normal){
      // Preserve all disconnected surfaces. Spend 2 encoded components on
      // their unit normals instead of transporting three large float arrays.
      const vectors=new Float32Array(count*4)
      for(let j=0;j<count;j++){
        vectors[4*j]=array[3*j];vectors[4*j+1]=array[3*j+1];vectors[4*j+2]=array[3*j+2]
      }
      packed=encoder.encodeFilterOct(vectors,count,4,8)
      for(const list of [gltf.extensionsUsed,gltf.extensionsRequired])if(!list.includes('KHR_mesh_quantization'))list.push('KHR_mesh_quantization')
    }else if(filter){
      // A shared exponent improves delta coding on almost-planar surfaces.
      // Bound the quantization step for large world and tiled UV coordinates.
      let peak=0
      for(const v of array)peak=Math.max(peak,Math.abs(v))
      const floor=key==='POSITION'?16:key==='_CAVITY'?10:13
      const bits=Math.max(floor,Math.ceil(Math.log2(peak))+(key==='POSITION'?12:key==='_CAVITY'?9:12))
      packed=encoder.encodeFilterExp(array,count,stride,Math.min(bits,24),'SharedComponent')
    }else packed=bytesOf(array)
    const byteStride=normal?4:stride
    const bytes=encoder.encodeGltfBuffer(packed,count,byteStride,mode)
    // Repeated actors can differ by just one custom channel. Reuse the
    // encoded views but keep each accessor's own offsets, bounds and IDs.
    const codec=filter?(normal?'OCTAHEDRAL':'EXPONENTIAL'):'NONE'
    const signature=`${mode}:${codec}:${byteStride}:${count}:${hash(bytes)}`
    let bufferView=packedViews.get(signature)
    if(bufferView===undefined){
      bufferView=addView(bytes,{byteLength:packed.byteLength,target:index?34963:34962,...(!index&&{byteStride})},
        {count,byteStride,mode,...(filter&&{filter:codec})})
      packedViews.set(signature,bufferView)
    }
    const componentType=index?(stride===2?5123:5125):normal?5120:a.componentType
    return gltf.accessors.push({...a,...box,bufferView,count,byteOffset:0,componentType,...(normal&&{normalized:true})})-1
  }
  function preserve(i){
    if(pass.has(i))return pass.get(i)
    const a=structuredClone(source.accessors[i])
    let id
    if(a.bufferView!=null&&source.bufferViews[a.bufferView].extensions?.[extension]?.mode==='TRIANGLES'&&!a.sparse){
      id=put(i,read(i),'indices')
    }else{
      if(a.bufferView!=null)a.bufferView=copyView(a.bufferView)
      if(a.sparse)for(const part of [a.sparse.indices,a.sparse.values])part.bufferView=copyView(part.bufferView)
      id=gltf.accessors.push(a)-1
    }
    pass.set(i,id);return id
  }
  function mapAttributes(attrs){for(const key in attrs)attrs[key]=preserve(attrs[key])}
  const protectedMeshes=new Set()
  for(const node of gltf.nodes){
    const instances=node.extensions?.EXT_mesh_gpu_instancing
    if(instances)mapAttributes(instances.attributes)
    if(node.skin!=null||node.name?.endsWith('_line'))protectedMeshes.add(node.mesh)
  }
  for(const anim of gltf.animations??[])for(const s of anim.samplers){s.input=preserve(s.input);s.output=preserve(s.output)}
  for(const skin of gltf.skins??[])if(skin.inverseBindMatrices!=null)skin.inverseBindMatrices=preserve(skin.inverseBindMatrices)
  for(const image of gltf.images??[]){
    if(image.bufferView!=null)image.bufferView=copyView(image.bufferView)
    else if(!/^(?:\w+:|\/)/.test(image.uri))image.uri='../views/'+image.uri
  }
  // Page descriptors list the index sequence followed by each attribute in
  // primitive order. The original, lossless vertex streams stay in /views/.
  // Repack the shared index view to avoid a 70 MB decode for a single hand.
  function page(p,indices,attrs,split){
    const packed=encoder.encodeGltfBuffer(bytesOf(indices),indices.length,indices.BYTES_PER_ELEMENT,'INDICES')
    if(indexSize+packed.length>3*MiB)flushIndices()
    if(!indexSize)indexStream=streams.push(null)-1
    const ids=[ranges.push([indexStream,indexSize,packed.length,indices.length,indices.BYTES_PER_ELEMENT])-1]
    indexParts.push(packed);indexSize+=packed.length
    let offset=0
    const cell=[]
    for(const [key,i] of Object.entries(p.attributes)){
      const a=source.accessors[i],r=source.bufferViews[a.bufferView].extensions[extension]
      if(split){
        const data=attrs[key],stride=width[a.type]*4,count=data.byteLength/stride
        const bytes=encoder.encodeGltfBuffer(bytesOf(data),count,stride,'ATTRIBUTES')
        ids.push(ranges.push([streams.length,offset,bytes.length,count,stride])-1)
        cell.push(bytes);offset+=bytes.length
      }else ids.push(ranges.push([originalIds[r.buffer],r.byteOffset||0,r.byteLength,r.count,r.byteStride,r.filter])-1)
    }
    if(split)streams.push(['/lod/'+save(Buffer.concat(cell),'.bin',detail),offset])
    return pages.push(ids)-1
  }
  for(const [m,mesh] of gltf.meshes.entries()){
    const count=mesh.primitives.length
    for(let n=0;n<count;n++){
      const p=source.meshes[m].primitives[n],out=mesh.primitives[n]
      const pos=source.accessors[p.attributes.POSITION]
      const eligible=!protectedMeshes.has(m)&&!p.targets&&!p.extensions&&(p.mode??4)===4&&p.indices!=null&&
        !source.accessors[p.indices].sparse&&p.attributes.NORMAL!=null&&pos.count>=192&&Object.values(p.attributes).every(i=>{
          const a=source.accessors[i],r=source.bufferViews[a.bufferView]?.extensions?.[extension]
          return !a.sparse&&a.componentType===5126&&r?.mode==='ATTRIBUTES'&&r.byteStride===width[a.type]*4&&a.count===r.count&&!a.byteOffset
        })
      function keep(){
        if(p.indices!=null)out.indices=preserve(p.indices)
        mapAttributes(out.attributes);for(const target of out.targets??[])mapAttributes(target)
      }
      if(!eligible){keep();continue}
      const indices=read(p.indices),attrs={},identity=createHash('sha256').update(bytesOf(indices))
      for(const [key,i] of Object.entries(p.attributes)){
        attrs[key]=read(i);identity.update(key).update(bytesOf(attrs[key]))
      }
      const digest=identity.digest('hex'),previous=dedup.get(digest)
      if(previous){Object.assign(out,previous);continue}
      const span=pos.max.map((x,i)=>x-pos.min[i]),axis=span.indexOf(Math.max(...span))
      const divide=count>1&&span[axis]>120&&pos.count>42000&&gltf.materials[p.material]?.alphaMode!=='BLEND'&&
        Object.keys(attrs).every(k=>!k.startsWith('_')||k==='_CAVITY')
      const {pieces,border}=divide?partition(indices,attrs.POSITION,axis,pos.min[axis],span[axis],Math.min(12,Math.ceil(pos.count/30000))):{pieces:[indices]}
      const split=pieces.length>1
      for(const [k,cell] of pieces.entries()){
        const full=split?compact(cell,{...attrs,border}):{indices,attributes:attrs}
        const boundary=full.attributes.border
        if(boundary)delete full.attributes.border
        const low=reduce(new Uint32Array(full.indices),full.attributes,boundary)
        // A disconnected surface may have no safe edge collapses. Keep
        // its topology intact but stream precision like any other page.
        const progressive=!!low||full.attributes.POSITION.length>=3*1024
        if(!progressive&&!split){
          keep()
          dedup.set(digest,{indices:out.indices,attributes:out.attributes})
          break
        }
        const base=low??full,primitive=k?structuredClone(p):out
        if(k)mesh.primitives.push(primitive)
        primitive.indices=put(p.indices,base.indices,'indices')
        const box=split?bounds(full.attributes.POSITION):{min:pos.min,max:pos.max}
        for(const [key,i] of Object.entries(p.attributes)){
          const filter=progressive&&((key==='POSITION'&&!split)||key==='NORMAL'||key==='TEXCOORD_0'||key==='_CAVITY')
          primitive.attributes[key]=put(i,base.attributes[key],key,filter,key==='POSITION'?box:undefined)
        }
        if(progressive){
          const lod=page(p,full.indices,full.attributes,split)
          primitive.extras={...primitive.extras,lod}
          if(!split)dedup.set(digest,{indices:primitive.indices,attributes:primitive.attributes,extras:primitive.extras})
        }
      }
    }
  }
  flush()
  flushIndices()
  const name=save(Buffer.from(JSON.stringify(gltf)),'.gltf',files)
  const sum=o=>Object.values(o).reduce((a,b)=>a+b,0)
  console.log(model,'original',original.reduce((a,b)=>a+(b?.length||0),0),'base',sum(files),'detail',sum(detail),'pages',pages.length,'rss',Math.round(process.memoryUsage().rss/MiB))
  return {model:name,files,detail}
}
const manifest={},index=new URL('../src/lod.json',import.meta.url)
const previous=existsSync(index)?JSON.parse(readFileSync(index)):{}
for(const [id,view] of Object.entries(views))manifest[id]=compile(view)
writeFileSync(index,JSON.stringify(manifest))
function owned(packs){return new Set(Object.values(packs).flatMap(pack=>Object.keys({...pack.files,...pack.detail})))}
const live=owned(manifest)
for(const name of owned(previous))if(!live.has(name)&&/^[0-9a-f]{20}\.(bin|gltf)$/.test(name)){
  const file=new URL(name,output)
  if(existsSync(file))unlinkSync(file)
}
