import { BufferGeometry, Color, DoubleSide, DynamicDrawUsage, Group, InstancedBufferAttribute, InstancedMesh, Matrix4, MeshStandardMaterial, Vector3, Vector4 } from 'three'
import { canopyGeometry } from './canopyGeometry.js'
import { understoryGeometry } from './understoryGeometry.js'
import { forestGround } from './forestGround.js'
import { groveIndex } from './groveIndex.js'

const radii=[39,55,76,100]
const nearRadii=[10,14,19,24]
const golden=2.39996323
function hash(x,z){
  let n=Math.imul(x,73856093)^Math.imul(z,19349663)
  n=Math.imul(n^(n>>>16),0x7feb352d)
  n=Math.imul(n^(n>>>15),0x846ca68b)
  return (n^(n>>>16))>>>0
}

// Batches grow to their local high-water mark. Changing cells reuses the
// same GPU buffers and updates only the occupied prefix, not the whole park.
function batch(group,geometry,material,tint){
  let mesh,ranges,count=0
  function append(matrix,color,reach){
    if(!mesh||count===mesh.instanceMatrix.count){
      const old=mesh,capacity=Math.max(32,count*2)
      const shape=new BufferGeometry().setIndex(geometry.index)
      for(const name in geometry.attributes)shape.setAttribute(name,geometry.attributes[name])
      ranges=new InstancedBufferAttribute(new Float32Array(capacity),1).setUsage(DynamicDrawUsage)
      shape.setAttribute('groveRange',ranges)
      mesh=new InstancedMesh(shape,material,capacity)
      mesh.name='Grove_'+material.name
      mesh.instanceMatrix.setUsage(DynamicDrawUsage)
      if(tint){
        mesh.setColorAt(0,color)
        mesh.instanceColor.setUsage(DynamicDrawUsage)
      }
      if(old){
        mesh.instanceMatrix.array.set(old.instanceMatrix.array)
        if(tint)mesh.instanceColor.array.set(old.instanceColor.array)
        ranges.array.set(old.geometry.attributes.groveRange.array)
        group.remove(old);old.dispose();old.geometry.dispose()
      }
      mesh.receiveShadow=true
      // Proxies keep casting the same stable shadow. The additional twigs
      // never cause a redraw of a 4096-square sun map when the camera moves.
      mesh.frustumCulled=false
      group.add(mesh)
    }
    mesh.setMatrixAt(count,matrix)
    if(tint)mesh.setColorAt(count,color)
    ranges.setX(count++,reach)
  }
  function publish(){
    mesh.visible=count>0
    mesh.count=count
    if(count){
      upload(mesh.instanceMatrix,count)
      upload(ranges,count)
      if(tint)upload(mesh.instanceColor,count)
    }
    count=0
  }
  return {append,publish}
}
function upload(attribute,count){
  attribute.clearUpdateRanges()
  attribute.addUpdateRange(0,count*attribute.itemSize)
  attribute.needsUpdate=true
}

// Apply wind and range scaling in local space. Both eras and the reflected
// view use the same eye, so there is no half-frame of mismatched foliage.
function finish(part,map,eye,clock,willow,aerial){
  const green=part==='foliage'||part==='leaves'
  const material=new MeshStandardMaterial({name:part,vertexColors:true,roughness:1,side:DoubleSide,
    map:map||null,alphaTest:map?.31:0,alphaToCoverage:!!map})
  material.customProgramCacheKey=()=>`grove:${green}:${willow}:${aerial}`
  material.onBeforeCompile=shader=>{
    shader.uniforms.groveEye=eye
    shader.uniforms.tick=clock
    shader.vertexShader=`uniform vec4 groveEye;uniform float tick;attribute float groveRange;\n`+shader.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
      vec3 origin=instanceMatrix[3].xyz;
      vec3 gap=origin-groveEye.xyz;
      ${aerial?'gap.y*=.52;':''}
      float factor=1.-smoothstep(.73*groveRange,groveRange,length(gap));
      transformed*=factor;
      ${green?`float phase=dot(origin.xz,vec2(.42,.19))+tick*1.02;
        transformed.xz+=vec2(.018,.009)*sin(phase+position.y)*factor*(.9+position.y);`:''}`)
    if(willow)shader.vertexShader=shader.vertexShader.replace('#include <uv_vertex>','#include <uv_vertex>\n vMapUv.y=1.-vMapUv.y;')
    if(map){
      // In a fly-through, keep the actual folded blades and woody shoots,
      // not a magnified botanical cutout running through the lens.
      shader.vertexShader='varying vec3 leafWorld;\n'+shader.vertexShader.replace('#include <project_vertex>',`
        leafWorld=(instanceMatrix*vec4(transformed,1.)).xyz;
        #include <project_vertex>`)
      shader.fragmentShader='uniform vec4 groveEye;varying vec3 leafWorld;\n'+shader.fragmentShader.replace('#include <alphatest_fragment>',`
        diffuseColor.a*=smoothstep(2.2,5.8,distance(leafWorld,groveEye.xyz));
        #include <alphatest_fragment>`)
    }
    if(green)shader.fragmentShader=shader.fragmentShader.replace('#include <lights_physical_fragment>',`#include <lights_physical_fragment>
      material.specularColor=vec3(.001);
      material.specularColorBlended=material.specularColor;
      material.specularF90=.004;`)
  }
  return material
}

export function woodland(scene,model,id,clock,settings){
  model.updateMatrixWorld(true)
  const group=new Group(),eye={value:new Vector4()},last=new Vector3(Infinity,0,0)
  group.name='NearWoodland'
  scene.add(group)
  const ground=forestGround(model),index=groveIndex(model,eye)
  const winter=id==='snow',materials=new Map(),batches=new Map(),geometry=new Map()
  const stats={crowns:0,sprays:0,trees:0,floor:0}
  const matrix=new Matrix4(),size=new Vector3()
  const colors=(winter?[0xaababc,0x95a7ad,0xc0cdcd,0x889999]:[0x435f3c,0x354f35,0x597543,0x446849]).map(hex=>new Color(hex))
  let tier=-1,revision=-1,radius,near,position
  function place(stage,seed,x,y,z,w,h,angle,reach,color,map,willow=false){
    const key=stage+seed
    let shape=geometry.get(key)
    if(!shape){
      if(stage==='floor'||stage==='trunk'){
        const floor=understoryGeometry(winter,seed)
        geometry.set('trunk'+seed,{trunk:floor.trunk})
        geometry.set('floor'+seed,{floor:floor.floor})
        shape=geometry.get(key)
      }else{
        shape=canopyGeometry(stage,seed)
        geometry.set(key,shape)
      }
    }
    matrix.makeRotationY(angle).scale(size.set(w,h,w)).setPosition(x,y,z)
    for(const part in shape){
      const geom=shape[part]
      if(!geom)continue
      const textured=part==='foliage',tint=textured||part==='leaves'
      const aerial=stage==='mid'||stage==='trunk'
      const finishKey=(textured?map.uuid:part)+aerial
      const batchKey=key+finishKey
      let pool=batches.get(batchKey)
      if(!pool){
        if(!materials.has(finishKey))materials.set(finishKey,finish(part,textured?map:null,eye,clock,textured&&willow,aerial))
        pool=batch(group,geom,materials.get(finishKey),tint)
        batches.set(batchKey,pool)
      }
      pool.append(matrix,color,reach)
    }
  }
  function crown(item,x,y,z,r,h){
    const horizontal=(x-position.x)**2+(z-position.z)**2,vertical=(y-position.y)**2
    const reach=radius*item.range
    if(horizontal+.52**2*vertical>(reach+1.5)**2)return
    const n=hash(Math.round(x*57),Math.round(z*57)),seed=n&3,angle=n*.000001
    const {color,map,willow}=item
    // Broad tilted cards extend sideways above their own base. Keep this
    // footprint instead of squeezing the 3D crown to its vertical projection.
    const width=Math.max(r*1.22,h*.91)
    place('mid',seed,x,y,z,width,h*1.13,angle,reach,color,map,willow)
    stats.crowns++
    const fine=Math.max(9,near*Math.min(1,1.5*item.range))+Math.min(5,r)
    if(horizontal+vertical<(fine+1.5)**2){
      place('near',seed,x,y,z,width,h*1.13,angle,fine,color,map,willow)
      stats.sprays++
    }
    if(!item.hill)return
    const base=ground(x,z)
    if(base!==undefined&&y>base+.5){
      const height=y-base
      place('trunk',seed,x,base,z,Math.min(height,5),height,angle,reach)
    }
  }
  function underplant(x,y,z){
    if(y<.2||(x-position.x)**2+(y-position.y)**2+(z-position.z)**2>(near+1.5)**2)return
    const n=hash(Math.round(10*x),Math.round(10*z))
    const scale=.63+(n>>>24)*.0014
    place('floor',n&3,x,y-.07,z,scale,scale,golden*(n&255),near)
    stats.floor++
  }
  function forestFloor(){
    // Stable jitter in world metres, not camera-relative randomness. Only
    // sample actual dry woodland triangles, never the paved hero set or water.
    const step=7,span=radius+2
    for(let i=Math.floor((position.x-span)/step);i<=Math.floor((position.x+span)/step);i++){
      for(let j=Math.floor((position.z-span)/step);j<=Math.floor((position.z+span)/step);j++){
        const n=hash(i,j),seed=n&3
        const x=step*(i+.16+(n>>>8&255)/375),z=step*(j+.16+(n>>>16&255)/375)
        const d2=(x-position.x)**2+(z-position.z)**2
        if(d2>span*span)continue
        const y=ground(x,z)
        if(y===undefined||d2+(.52*(y-position.y))**2>span*span)continue
        const angle=golden*(n&255)
        if(d2+(y-position.y)**2<(near+2)**2){
          const scale=.64+(n>>>24)/385
          place('floor',seed,x,y-.04,z,scale,scale,angle,near)
          stats.floor++
        }
        // Su's western gardens already have densely planted original trees.
        if(y<2.4||ground.park(x,z)!==undefined||(n&12)===0)continue
        const h=4.2+(n>>>24)*.017
        const w=h*(.44+.17*((n>>>4)&3)/3)
        place('trunk',seed,x,y,z,h*.79,h,angle,radius)
        stats.trees++
        crown({color:colors[(n>>>2)&3],map:index.broadleaf,range:1},x,y+h,z,w,w*.93)
      }
    }
  }
  function update(camera){
    position=camera.position
    eye.value.set(position.x,position.y,position.z,radii[settings.tier])
    if(last.distanceToSquared(position)<1&&tier===settings.tier&&revision===ground.revision)return
    tier=settings.tier;revision=ground.revision
    radius=radii[tier];near=nearRadii[tier]
    last.copy(position)
    stats.crowns=stats.sprays=stats.trees=stats.floor=0
    index.visit(position,radius,crown,underplant)
    forestFloor()
    for(const pool of batches.values())pool.publish()
  }
  return {update,swap:ground.swap,stats}
}
