import { Matrix4, Uint8BufferAttribute, Vector3 } from 'three'

const tile=32
const key=(x,z)=>x*65536+z

// geo.crown exports three consecutive quads with a common diagonal midpoint.
// The trailing ribbons on farwillow share the same material but not this
// topology. Never replace the bent, individually authored foreground fans.
function readCrowns(mesh,visit){
  const g=mesh.geometry,p=g.attributes.position
  if(!g.index||g.index.count!==p.count*1.5)return
  const a=new Vector3(),b=new Vector3(),c=new Vector3(),center=new Vector3(),other=new Vector3()
  const vertex=(v,i)=>v.fromBufferAttribute(p,i)
  function matching(i){
    other.addVectors(vertex(a,i),vertex(c,i+2)).multiplyScalar(.5)
    return center.distanceToSquared(other)<.0001
  }
  let matched=0,mask
  for(let i=0;i+11<p.count;){
    center.addVectors(vertex(a,i),vertex(c,i+2)).multiplyScalar(.5)
    if(!matching(i+4)||!matching(i+8)){i+=4;continue}
    if(i!==matched&&!mask){mask=new Uint8Array(p.count);mask.fill(1,0,matched)}
    mask?.fill(1,i,i+12)
    const radius=vertex(a,i).distanceTo(vertex(b,i+1))*.5
    const height=Math.abs(center.y-a.y)
    visit(center,radius,height)
    matched+=12;i+=12
  }
  if(!matched)return
  if(matched!==p.count){
    if(!mask){mask=new Uint8Array(p.count);mask.fill(1,0,matched)}
    g.setAttribute('isCrown',new Uint8BufferAttribute(mask,1))
  }
  return matched===p.count?'all':'mixed'
}

// Both lake reflection and main pass use the real eye. Proxy shadows stay
// fixed in the shadow atlas rather than redrawing it as the visitor moves.
function fadeCards(mesh,kind,eye,range,materials){
  const source=mesh.material
  let variants=materials.get(source)
  if(!variants)materials.set(source,variants=new Map())
  const key=`${kind}:${range}`
  if(!variants.has(key)){
    const m=source.clone()
    m.customProgramCacheKey=()=>`${source.customProgramCacheKey()}:grove:${key}`
    m.onBeforeCompile=(s,r)=>{
      source.onBeforeCompile(s,r)
      s.uniforms.groveEye=eye
      const mixed=kind==='mixed'
      s.vertexShader=`uniform vec4 groveEye; varying float cardCover;
        ${mixed?'attribute float isCrown;':''}\n`+s.vertexShader.replace('#include <project_vertex>',`
        float reach=groveEye.w*${range.toFixed(2)};
        vec3 delta=(groveEye.xyz-surfacePos)*vec3(1.,.52,1.);
        cardCover=smoothstep(.55*reach,.84*reach,length(delta));
        ${mixed?'cardCover=mix(1.,cardCover,isCrown);':''}
        #include <project_vertex>`)
      s.fragmentShader='varying float cardCover;\n'+s.fragmentShader.replace('#include <alphatest_fragment>',`
        diffuseColor.a*=cardCover;
        #include <alphatest_fragment>`)
    }
    variants.set(key,m)
  }
  mesh.material=variants.get(key)
}

// Keep repeated trees as local templates, not one record for each of the
// hundreds of thousands of individual sprays on Su Causeway. The visibility
// pass will later rewrite instanceMatrix, so capture immutable transforms now.
export function groveIndex(model,eye){
  const cells=new Map(),materials=new Map(),matrix=new Matrix4(),point=new Vector3()
  function cell(x,z){
    const k=key(Math.floor(x/tile),Math.floor(z/tile))
    let list=cells.get(k)
    if(!list)cells.set(k,list=[])
    return list
  }
  let broadleaf
  for(const root of model.children){
    const hill=root.name.startsWith('Hills')
    let plantFloor=/^(OldCamphor|JinshaCamphor|SuDiCamphor|SuDiPlane|farwillow|farpeach|BankGrove|SuFringe|SuCopse)/.test(root.name)
    root.traverse(mesh=>{
      if(!mesh.isMesh||!mesh.material.name.startsWith('crown'))return
      const {map,color,name}=mesh.material
      // Each old camphor already carries 180 individual woody tips. A
      // tip needs finer geometry much later than a whole distant tree.
      const range=hill?1:root.name.startsWith('OldCamphor')?.18:/^far|^Renfeng/.test(root.name)?.39:.63
      const template=[]
      const kind=readCrowns(mesh,(pos,r,h)=>{
        if(mesh.isInstancedMesh)template.push(pos.x,pos.y,pos.z,r,h)
        else{
          point.copy(pos).applyMatrix4(mesh.matrixWorld)
          const scale=mesh.matrixWorld.getMaxScaleOnAxis()
          cell(point.x,point.z).push({x:point.x,y:point.y,z:point.z,r:r*scale,h:h*scale,map,color,range,hill})
        }
      })
      if(!kind)return
      if(hill)broadleaf=map
      fadeCards(mesh,kind,eye,range,materials)
      if(!mesh.isInstancedMesh)return
      const data=new Float32Array(template)
      for(let i=0;i<mesh.count;i++){
        mesh.getMatrixAt(i,matrix);matrix.premultiply(mesh.matrixWorld)
        const e=matrix.elements
        cell(e[12],e[14]).push({data,transform:new Float32Array(e),scale:matrix.getMaxScaleOnAxis(),
          map,color,range,willow:name==='crownwillow',plantFloor})
      }
      plantFloor=false
    })
  }
  function visit(pos,radius,add,underplant){
    // Include the reach of off-cell branches, not just the trunk origin.
    const span=radius+24
    for(let x=Math.floor((pos.x-span)/tile);x<=Math.floor((pos.x+span)/tile);x++){
      for(let z=Math.floor((pos.z-span)/tile);z<=Math.floor((pos.z+span)/tile);z++){
        const entries=cells.get(key(x,z))
        if(!entries)continue
        for(const item of entries){
          if(!item.data){add(item,item.x,item.y,item.z,item.r,item.h);continue}
          const {data,transform:e,scale}=item
          const reach=radius*item.range+24
          if((e[12]-pos.x)**2+(e[14]-pos.z)**2>reach*reach)continue
          if(item.plantFloor)underplant(e[12],e[13],e[14])
          for(let i=0;i<data.length;i+=5){
            const x=data[i],y=data[i+1],z=data[i+2]
            add(item,e[0]*x+e[4]*y+e[8]*z+e[12],e[1]*x+e[5]*y+e[9]*z+e[13],
              e[2]*x+e[6]*y+e[10]*z+e[14],data[i+3]*scale,data[i+4]*scale)
          }
        }
      }
    }
  }
  return {visit,broadleaf}
}
