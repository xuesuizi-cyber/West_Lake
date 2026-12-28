import * as T from 'three'
import { skyDome } from './skies.js'
import { lake } from './lake.js'
import { surfaceDetails } from './performance.js'
import { setup as gestures } from './gestures.js'
import { setup as procession } from './eraCast.js'
import { applyCavity } from './cavity.js'
import { dress } from './textiles.js'
import { groundLight } from './groundLight.js'
import { expressions } from './expressions.js'
import { woodland } from './woodland.js'

// Zenith, humid horizon, sun halo, key, fill, shallow scattering, key lux, fog.
const palette={
  su:      [0x93b4ce,0xc2d6e2,0xffdfa0,0xffebc8,0xe9fff1,0x254f4d,2.78,.00115],
  willow:  [0x9ebcad,0xd6ebd4,0xfff0c3,0xffedc4,0xeafff9,0x22574c,2.78,.0095],
  lotus:   [0x4795b4,0xd4e6df,0xffdfa0,0xffe6bb,0xfff6ee,0x295a53,3.25,.0031],
  pools:   [0x0b1532,0x526684,0xffcd88,0xf6debd,0xffe8cf,0x19334a,1.23,.0038],
  leifeng: [0x65586c,0x70473a,0xff9c39,0xffad57,0xffdfbf,0x331d17,3.74,.00062],
  nanping: [0x6e829e,0xffdeb3,0xffb766,0xffc588,0xffebd8,0x624632,3.42,.0042],
  moon:    [0x12274a,0x496889,0xffedc1,0xb1caff,0xd6e4fb,0x14324a,1.03,.00041],
  snow:    [0xd8e1e8,0xe2edf2,0xfffbf1,0xfff9ed,0xe7f2ff,0x839aab,1.08,.0027]
}
const {sin,cos,PI}=Math
const vec=([x,y,z])=>new T.Vector3(x,z,-y)
const smooth=T.MathUtils.smoothstep

function prepare(model,night){
  const materials=new Set(),flicker=[]
  for(const root of model.children){
    const shadow=!/Hills|^far|grass|^Carp/i.test(root.name)
    root.traverse(obj=>{
      if(!obj.isMesh)return
      const m=obj.material
      obj.castShadow=shadow&&(!m.transparent||m.name.startsWith('crown'))
      obj.receiveShadow=true
      if(materials.has(m))return
      materials.add(m)
      m.side=T.DoubleSide
      // Glass panes and corneal films have a single transmitting surface.
      // Do not toggle and recompile front/back variants during every pass.
      if(m.name==='window'||m.name==='cornea')m.forceSinglePass=true
      for(const tex of [m.map,m.normalMap,m.roughnessMap])if(tex)tex.anisotropy=8
      if(m.name.startsWith('crown')){
        m.alphaTest=.32
        m.alphaToCoverage=true
        m.transparent=false
        m.depthWrite=true
        m.emissive.copy(m.color).multiplyScalar(night?.015:.043)
        m.emissiveMap=m.map
      }
      if(m.name==='lotusDew'){
        m.side=T.FrontSide
        m.thickness=.0028
        m.ior=1.333
      }
      if(/^(glow|amberPaper|moonPaper|candle)$/.test(m.name)){
        if(m.name==='amberPaper')m.emissive.set(0xffb962)
        const strength=m.emissiveIntensity*(night?m.name==='amberPaper'?.44:.81:1)
        flicker.push(t=>{m.emissiveIntensity=strength*(1+.026*sin(3.97*t)+.015*sin(7.02*t))})
      }
      if(m.name==='galleryLamp')m.emissive.set(0xffbf65)
      if(m.name.startsWith('eye_')){
        m.emissive.copy(m.color).multiplyScalar(night?.057:.091)
        m.emissiveMap=m.map
      }
    })
  }
  return flicker
}

// Local axes matter: a scull crosses the water bow first, never sliding sideways.
function wildlife(model,movers,shadowMotion){
  const up=new T.Vector3(0,1,0),pitchAxis=new T.Vector3(0,0,1)
  for(const obj of model.children){
    const name=obj.name
    if(!/^(Boat_|BirdOriole|Carp|Duck|Perch)/.test(name))continue
    const p=obj.position.clone(),q=obj.quaternion.clone()
    const forward=new T.Vector3(1,0,0).applyQuaternion(q)
    const phase=p.x*.81+p.z*.73
    if(name.startsWith('Boat_')){
      const extent=/^Boat_(Reach|Barge)/.test(name)?13.42:/^Boat_(Willow|SuPainted)/.test(name)?3.87:1.13
      shadowMotion.push(new T.Sphere(p,9+extent))
      movers.push(t=>{
        obj.position.copy(p).addScaledVector(forward,extent*sin(t*.09+p.z))
        obj.position.y+=sin(t*1.25+p.x)*.012
        obj.quaternion.copy(q)
        obj.rotateY(.008*sin(t*.51+phase))
        obj.rotateX(.006*sin(t*1.29))
      })
    }else if(name.startsWith('Duck')){
      const number=Number(name.slice(4)),lag=number-(number>=7?7:1),d=number*2.39996
      const heading=Math.round(Math.atan2(-forward.z,forward.x)*2/PI)*PI/2
      const axis=new T.Vector3(cos(heading),0,-sin(heading)),lateral=new T.Vector3(-sin(heading),0,-cos(heading))
      movers.push(t=>{
        const a=(t-.16*lag)*.179
        obj.position.copy(p).addScaledVector(axis,1.29*sin(a)).addScaledVector(lateral,.16*sin(a)+.061*sin(t*.719+d))
        obj.position.y+=.0034*sin(t*2.42+d)
        obj.quaternion.copy(q)
        obj.rotateY(.168*sin(t*.781+d)+PI*smooth(-cos(a),-.18,.18))
        obj.rotateZ(-.032*sin(t*2.21+d))
        obj.rotateX(.049*sin(t*3.13+d))
      })
    }else if(name.startsWith('Perch')){
      movers.push(t=>{
        const a=(t+Math.abs(p.x))%5.8
        const rise=Math.max(0,1-((a-.18)/.18)**2)
        obj.position.y=p.y+rise*.128
        obj.quaternion.copy(q)
        obj.rotateOnAxis(up,.247*sin(t*1.53-p.z))
        obj.rotateOnAxis(pitchAxis,-.117*sin(t*4.2+p.x)+rise*.134)
      })
    }else if(name.startsWith('Carp')){
      const seed=Math.abs(p.x-p.z)
      movers.push(t=>{
        const a=t*.47+seed
        obj.position.set(p.x+.79*cos(a),p.y+.011*sin(a*4.1),p.z-.79*sin(a))
        obj.quaternion.setFromAxisAngle(up,a+PI/2+.06*sin(4*a))
      })
    }else{
      movers.push(t=>{
        const a=t*1.13+p.z
        obj.position.set(p.x+sin(a)*.91,p.y+sin(2*a)*.31,p.z+cos(a)*.84)
        obj.quaternion.setFromAxisAngle(up,a)
        obj.rotateZ(.17*cos(2*a))
      })
    }
  }
}

function footfalls(model){
  const floor=new T.PlaneGeometry(1,1).rotateX(-Math.PI/2)
  const shade=new T.ShaderMaterial({
    transparent:true,depthWrite:false,vertexShader:`varying vec2 st;
      #include <common>
      #include <logdepthbuf_pars_vertex>
      void main(){st=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
        #include <logdepthbuf_vertex>
      }`,
    fragmentShader:`varying vec2 st;
      #include <logdepthbuf_pars_fragment>
      void main(){
        #include <logdepthbuf_fragment>
        float d=length(st-.5);
        gl_FragColor=vec4(.012,.011,.009,.65*pow(1.-smoothstep(0.,.5,d),1.7));
      }`
  })
  // Follow the curved paving at both heels. A horizontal card would run
  // through the rising deck on one side and float above it on the other.
  const soleMarks={
    '0028':[.082,.078,-.083,.069],'0040':[.211,.064,-.214,.044],
    '0081':[.111,-.026,-.156,.206],'0102':[.20,.097,-.119,.004],'0161':[.179,.018,-.156,.055]
  }
  const horse=model.getObjectByName('Song_Bay')
  const axis=horse&&new T.Vector3(0,0,-1).applyQuaternion(horse.quaternion)
  const up=new T.Vector3(0,1,0)
  for(const actor of model.children){
    if(!/^(Person_|Song_Person_|Today_Scan)/.test(actor.name))continue
    const mark=soleMarks[actor.name.slice(10)]
    const spot=new T.Mesh(floor,shade)
    spot.position.y=.017
    spot.scale.set(1.16,1,.93)
    actor.add(spot)
    if(!mark)continue
    const local=axis.clone().applyQuaternion(actor.quaternion.clone().invert())
    const grade=-3.66/16.75*actor.position.dot(axis)/8.5
    spot.quaternion.setFromUnitVectors(up,up.clone().addScaledVector(local,-grade).normalize())
    for(let k=0;k<4;k+=2){
      const foot=new T.Mesh(floor,shade)
      foot.position.set(mark[k],0,mark[k+1])
      foot.position.y=grade*foot.position.dot(local)+.009
      foot.scale.set(.327,1,.49)
      foot.quaternion.copy(spot.quaternion)
      actor.add(foot)
    }
  }
}

function weather(id,tick){
  const snow=id==='snow',rain=id==='su'||id==='willow'
  const count=snow?5200:rain?3200:105
  const geometry=new T.BufferGeometry(),positions=new Float32Array(count*3)
  for(let k=0;k<positions.length;k++)positions[k]=Math.random()*34-17
  geometry.setAttribute('position',new T.BufferAttribute(positions,3))
  const material=new T.ShaderMaterial({
    transparent:true,depthWrite:false,
    uniforms:{tick,shade:{value:new T.Color(snow?0xf9fbff:rain?0xc9ded5:0xeeb568)}},
    vertexShader:`
      #include <common>
      #include <logdepthbuf_pars_vertex>
      uniform float tick;
      varying float visibility;
      void main(){
        float eta=fract(position.x*2.23+position.z*.927);
        vec3 wind=vec3(${rain?'.29':'.21'},-${rain?'4.+eta*1.8':'.33+eta*.43'},.081);
        vec3 p=position+wind*tick;
        p.x+=${rain?'.06':'.31'}*sin(tick*.98+eta*5.7);
        p=cameraPosition+mod(p-cameraPosition+17.,34.)-17.;
        vec4 eye=viewMatrix*vec4(p,1.);
        gl_Position=projectionMatrix*eye;
        #include <logdepthbuf_vertex>
        float r=length(p-cameraPosition);
        gl_PointSize=clamp((${rain?'72.':snow?'29.':'34.'}+eta*15.)/r,1.5,${rain?'29.':'16.'});
        visibility=smoothstep(1.,3.,r)*(1.-smoothstep(14.,17.,r))*smoothstep(.03,.52,p.y);
      }`,
    fragmentShader:`
      #include <logdepthbuf_pars_fragment>
      uniform vec3 shade;
      varying float visibility;
      void main(){
        #include <logdepthbuf_fragment>
        vec2 q=gl_PointCoord-.5;
        q.x=${rain?'(q.x-.093*q.y)*5.1':'q.x'};
        float fade=1.-smoothstep(.07,.5,length(q));
        gl_FragColor=vec4(shade,fade*visibility*${rain?'.22':snow?'.82':'.68'});
      }`
  })
  const points=new T.Points(geometry,material)
  points.frustumCulled=false
  return points
}

export function environment(id,scene,model,sun,view,photo,ripples,fields,settings){
  const night=id==='pools'||id==='moon',colors=palette[id],clock={value:0}
  scene.fog=new T.FogExp2(colors[1],colors[7])
  scene.background=new T.Color(colors[1])
  const fill=new T.HemisphereLight(colors[4],night?0x896e66:0x9d9688,id==='pools'?1.11:night?.98:id==='snow'?1.92:id==='nanping'?1.19:1.63)
  const key=new T.DirectionalLight(colors[3],colors[6])
  let span=({leifeng:118,moon:44,pools:37,snow:170,willow:47})[id]||44
  const target=id==='leifeng'?[0,96,26]:id==='willow'?[0,14,3]:[0,0,4]
  key.target.position.copy(vec(target))
  const keyVector=sun.clone().multiplyScalar(310)
  key.position.copy(keyVector).add(key.target.position)
  key.castShadow=true
  Object.assign(key.shadow.camera,{left:-span,right:span,top:span,bottom:-span,near:1,far:620})
  key.shadow.mapSize.setScalar(settings.shadowSize)
  key.shadow.bias=-.000022
  key.shadow.normalBias=.016
  key.shadow.radius=1.6
  const water=lake(id,colors,sun,ripples,view.angles.find(([name])=>name==='花港观鱼'),model,settings)
  surfaceDetails(model,clock)
  applyCavity(model)
  const penumbra=groundLight(model,id,sun,water.surface)
  const movers=prepare(model,night)
  const forest=woodland(scene,model,id,clock,settings)
  const shadowMotion=[]
  wildlife(model,movers,shadowMotion)
  const perform=gestures(model,id,view.visitors,fields)
  const parade=id==='su'?procession(model):null
  const releaseCloth=dress(model,view.cloth,fields,clock)
  const emote=expressions(model,view.expressions)
  const today=[],song=[]
  if(parade)for(const group of model.children){
    if(group.name.startsWith('Song_'))song.push(group)
    if(group.name.startsWith('Today_'))today.push(group)
  }
  footfalls(model)
  const particles=['su','willow','snow'].includes(id)?weather(id,clock):null
  if(particles)scene.add(particles)
  // These lamps are under the moving bamboo canopy, not fixed points on
  // the lake. The nearest three boats also spill light onto their neighbours.
  if(id==='moon')for(const boat of model.children){
    if(!/^Boat_moon00[0-2]$/.test(boat.name))continue
    for(const [x,z,power] of [[-1.13,.11,3.84],[1.651,-.11,2.16]]){
      const lamp=new T.PointLight(0xffbd72,power,4.6,1.84)
      lamp.position.set(x,1.47,z)
      boat.add(lamp)
    }
  }
  const sky=skyDome(scene,colors,sun,night,clock,photo,view)
  // HDR sampling still works in WebGL2 without float colour attachments,
  // but assigning a lighting probe would make Three bake an RGBA16F PMREM.
  if(!settings.floatTargets)scene.environment=null
  const lampBands=new Set()
  if(id==='leifeng')model.traverse(obj=>{if(obj.material?.name==='galleryLamp')lampBands.add(obj.material)})
  scene.add(model,sky,key,key.target,fill,water.surface)
  for(const [at,color,power,range] of view.lights){
    const lamp=new T.PointLight(color,power,range,1.84)
    lamp.position.copy(vec(at))
    scene.add(lamp)
  }
  // Fixed sunlight: only clear and redraw the area swept by moving casters.
  // The shadow texture keeps the full static surroundings between frames.
  for(const obj of model.children){
    const reach=/^(Bird|Duck|Perch)/.test(obj.name)?2.4:
      obj.name.startsWith('Person_')?2.3:obj.name==='JingciStriker'?7:0
    if(reach)shadowMotion.push(new T.Sphere(obj.position.clone(),reach))
  }
  if(parade)shadowMotion.push(new T.Sphere(new T.Vector3(0,4,0),26))
  const area=new T.Box3(),projected=new T.Vector3()
  const stations=new Map(view.angles.map(([name,,[,at]])=>[name,vec(at)]))
  const yingbo=vec(target)
  const jinsha=stations.get('玉带晴虹')
  const renfeng=stations.get('仁风亭')
  let shadowZone='',filming=false,refresh=true,dirtyRegion=true
  // Compaction runs before Three's shadow pass. Publish the new frustum
  // immediately so a cut can keep just its actual off-camera casters.
  function anchorSun(camera){
    const shadow=key.shadow
    shadow.camera._reversedDepth=camera.reversedDepth
    shadow.camera.updateProjectionMatrix()
    key.updateMatrixWorld()
    key.target.updateMatrixWorld()
    shadow.updateMatrices(key)
    refresh=true
    return true
  }
  function updateShadow(renderer,camera){
    const shadow=key.shadow
    shadow.bias=camera.reversedDepth?.000022:-.000022
    if(!shadow.map||refresh||renderer.shadowMap.needsUpdate){
      if(shadow.map)shadow.map.scissorTest=false
      renderer.shadowMap.needsUpdate=true
      refresh=false
      dirtyRegion=true
      return
    }
    // Motion envelopes cover the entire route. Their projected rectangle
    // stays fixed until a full refresh (sun, locality, resolution or LOD).
    if(!dirtyRegion){
      renderer.shadowMap.needsUpdate=shadow.map.scissorTest
      return
    }
    dirtyRegion=false
    area.makeEmpty()
    for(const sphere of shadowMotion){
      if(!shadow.getFrustum().intersectsSphere(sphere))continue
      projected.copy(sphere.center).applyMatrix4(shadow.matrix)
      const r=(sphere.radius+.45)/(span*2)
      area.min.x=Math.min(area.min.x,projected.x-r)
      area.min.y=Math.min(area.min.y,projected.y-r)
      area.max.x=Math.max(area.max.x,projected.x+r)
      area.max.y=Math.max(area.max.y,projected.y+r)
    }
    if(area.min.x>=area.max.x)return
    const n=shadow.map.width
    const x=Math.max(0,Math.floor(area.min.x*n)),y=Math.max(0,Math.floor(area.min.y*n))
    shadow.map.scissor.set(x,y,Math.min(n,Math.ceil(area.max.x*n))-x,Math.min(n,Math.ceil(area.max.y*n))-y)
    shadow.map.scissorTest=true
    renderer.shadowMap.needsUpdate=true
  }
  return {
    shadow:key.shadow,forest,
    get targetBytes(){return water.targetBytes+8*key.shadow.mapSize.x*key.shadow.mapSize.y},
    get reflections(){return water.reflections},
    advance(time,dt,camera,progress,preset){
      filming=!preset
      clock.value=time
      forest.update(camera)
      for(const adjust of movers)adjust(time)
      perform(time,progress)
      emote(time,progress,preset)
      if(id==='leifeng'){
        const dusk=smooth(progress,.04,.91)
        sun.set(.034-.024*dusk,.176-.085*progress-.044*smooth(progress,.74,1),-1).normalize()
        keyVector.copy(sun).multiplyScalar(310)
        sky.material.uniforms.evening.value=progress
        const encounter=smooth(progress,.211,.253)*(1-smooth(progress,.359,.387))
        key.intensity=3.74-1.53*dusk
        const redSky=smooth(progress,.81,.963)
        fill.intensity=.324-.213*dusk+.84*encounter+.104*redSky
        scene.environmentIntensity=.078-.041*dusk+.147*encounter+.042*redSky
        for(const band of lampBands)band.emissiveIntensity=.009+4.6*smooth(progress,.745,.982)
        const atShore=camera.position.z>308
        const zone=atShore?'bridge':'hill'
        key.target.position.set(atShore?-15:-25,atShore?4:28,atShore?325:-208)
        projected.copy(key.target.position).add(keyVector)
        if(zone===shadowZone&&projected.equals(key.position))return false
        key.position.copy(projected)
        shadowZone=zone
        return anchorSun(camera)
      }
      if(!parade)return !key.shadow.map&&anchorSun(camera)
      parade(time,dt,progress,preset)
      // Re-anchor the orthographic sun only on a change of locality. Never
      // follow the dolly pixel-for-pixel; that makes the shadows swim.
      const zone=camera.position.distanceToSquared(renfeng)<65**2?'north':
        camera.position.z < -1250?'jinsha':camera.position.z>91?'carp':'yingbo'
      if(zone===shadowZone)return false
      shadowZone=zone
      span=zone==='jinsha'?121:44
      Object.assign(key.shadow.camera,{left:-span,right:span,top:span,bottom:-span})
      key.target.position.copy(zone==='yingbo'?yingbo:zone==='jinsha'?jinsha:zone==='carp'?stations.get('花港观鱼'):renfeng)
      key.position.copy(key.target.position).add(keyVector)
      return anchorSun(camera)
    },
    prepare(renderer,camera,modern){
      for(const obj of today)obj.visible=modern
      for(const obj of song)obj.visible=!modern
      // Refresh with precisely the cast that is about to be photographed;
      // its reflection and the principal image share one shadow pass.
      updateShadow(renderer,camera)
      water.prepare(renderer,scene,camera,clock.value,filming,modern)
    },
    resize(w,h){
      water.resize(w,h)
      const shadow=key.shadow,n=settings.shadowSize
      if(shadow.mapSize.x!==n){
        shadow.mapSize.setScalar(n)
        shadow.map?.setSize(n,n)
        refresh=true
      }
    },
    dispose(){
      key.shadow.dispose()
      photo.dispose();water.dispose();penumbra?.dispose();releaseCloth();release(scene)
    }
  }
}

export function release(root){
  const resources=new Set()
  root.traverse(obj=>{
    if(obj.isInstancedMesh)obj.dispose()
    if(obj.geometry)resources.add(obj.geometry)
    if(obj.customDepthMaterial)resources.add(obj.customDepthMaterial)
    if(obj.material){
      resources.add(obj.material)
      for(const value of Object.values(obj.material))if(value?.isTexture)resources.add(value)
    }
  })
  for(const resource of resources){
    if(resource.isTexture)resource.source.data?.close?.()
    resource.dispose()
  }
}
