import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { environment,release } from './environment.js'
import { skyCapture } from './skies.js'
import { fetchAssets } from './assets.js'
import { optics } from './optics.js'
import { visibility } from './visibility.js'
import { clearance } from './clearance.js'
import { syncSound } from './sound.js'
import { visitorTiles } from './visitorTiles.js'
import { meshStreams } from './meshStreams.js'
import { refinement } from './refinement.js'
import { releaseAfterUpload } from './uploadRelease.js'
import views from './views.json'

const vector=([x,y,z])=>new T.Vector3(x,z,-y)
const {smoothstep,lerp,radToDeg,degToRad}=T.MathUtils
let renderer
const handheld=matchMedia('(pointer: coarse)').matches||navigator.maxTouchPoints>1||navigator.deviceMemory<=4

function director(view,camera,aim){
  const pose=new Float64Array(7)
  // Cubics are prepared in Blender, with hard cuts between disjoint sites.
  return progress=>{
    const [start,end,a,b,c,d]=view.track.find(k=>progress<k[1])||view.track.at(-1)
    const f=(progress-start)/(end-start),k=1-f
    for(let i=0;i<7;i++)pose[i]=k*k*k*a[i]+3*k*k*f*b[i]+3*k*f*f*c[i]+f*f*f*d[i]
    camera.position.set(pose[0],pose[2],-pose[1])
    aim.set(pose[3],pose[5],-pose[4])
    camera.lookAt(aim)
    return pose[6]
  }
}

export async function loadView(id,canvas,signal,onframe,onroam,report){
  const view=views[id],night=id==='moon'||id==='pools'
  if(!renderer||renderer.domElement!==canvas){
    renderer?.dispose()
    const context=canvas.getContext('webgl2',{powerPreference:'high-performance',antialias:false,alpha:false})
    if(!context)throw new Error('WebGL 2 is required')
    // Floating-point reverse Z keeps early depth rejection on tile GPUs.
    // Older WebGL implementations retain the logarithmic depth path.
    const reverse=!!context.getExtension('EXT_clip_control')
    renderer=new T.WebGLRenderer({canvas,context,reversedDepthBuffer:reverse,logarithmicDepthBuffer:!reverse})
    renderer.toneMapping=T.ACESFilmicToneMapping
    renderer.shadowMap.enabled=true
    renderer.shadowMap.type=T.PCFShadowMap
    renderer.shadowMap.autoUpdate=false
  }
  const ladders=handheld?(await import('./mobileMips.json')).default:null
  const resources=await fetchAssets(view,night,signal,report,ladders)
  const loader=new GLTFLoader(resources.manager).setMeshoptDecoder(MeshoptDecoder)
  const closeDecoder=handheld&&meshStreams(loader,signal,resources.getChunk)
  const fields=Object.values(view.cloth)
  if(view.visitors)fields.push(view.visitors)
  if(view.clearance)fields.push(view.clearance)
  const binary=new T.FileLoader(resources.manager).setResponseType('arraybuffer')
  const [modelData,photoData,normalData,motionData]=await Promise.allSettled([
    loader.loadAsync('/views/'+view.model),skyCapture(view,night,resources.manager),
    new T.TextureLoader(resources.manager).loadAsync(__art__['ripples.webp']),
    Promise.all(fields.map(async({file})=>[file,new Float32Array(await binary.loadAsync('/views/'+file))]))
  ]).finally(()=>{
    if(closeDecoder)closeDecoder()
    resources.release()
  })
  const failed=[modelData,photoData,normalData,motionData].find(r=>r.status==='rejected')
  if(signal.aborted||failed){
    if(modelData.value)release(modelData.value.scene)
    normalData.value?.dispose();photoData.value?.dispose()
    if(failed)throw failed.reason
    return
  }
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(38,1,.08,9500)
  // Three normally sets this on first draw, after culling and reflection
  // setup. Both auxiliary passes need the same clip convention immediately.
  camera._reversedDepth=renderer.capabilities.reversedDepthBuffer
  const fieldData=new Map(motionData.value)
  const landscape=environment(id,scene,modelData.value.scene,vector(view.sun).normalize(),view,photoData.value,normalData.value,fieldData,handheld)
  const constrain=view.clearance&&clearance(fieldData.get(view.clearance.file))
  const previous=new T.Vector3()
  const visitors=view.visitors?visitorTiles(modelData.value.scene,renderer,handheld):null
  const details=handheld?refinement(renderer,modelData.value,resources,signal,(id==='su'?116:146)*1048576):null
  const act=t=>view.crossing?t*view.duration/view.crossing:t
  const lens=optics(renderer,camera,id,handheld)
  renderer.shadowMap.needsUpdate=true
  const controls=new OrbitControls(camera,canvas)
  const take=director(view,camera,controls.target)
  const normalMist=scene.fog.density
  const springHaze=scene.fog.color.clone(),lakeBlue=new T.Color(0x7699bf)
  const cull=visibility(modelData.value.scene,landscape.shadow)
  if(handheld)releaseAfterUpload(modelData.value.scene)
  controls.maxPolarAngle=Math.PI*.968
  controls.minDistance=.42
  controls.maxDistance=3600
  controls.enableDamping=true
  controls.dampingFactor=.105
  controls.zoomToCursor=true
  controls.addEventListener('start',onroam)
  const keys=new Set(), abort=new AbortController(), options={signal:abort.signal}
  let frame,progress=0,time=0,auto=true,playing=false,last=performance.now()
  let era=0,manual,angle='',lensAngle=38,comparison=0
  function projection(){
    const ratio=camera.aspect,portrait=innerWidth<=700&&innerHeight>570
    let width=1.02
    if(angle==='双峰插云')width=1.6
    else if(id==='pools')width=1.43
    else if(id==='nanping'&&(angle==='鐘聲'||auto&&progress>=.694))width=1.22
    else if(id==='leifeng')width=angle==='借伞'||auto&&progress>=.235&&progress<.368?1.1:.76
    else if(id==='su'&&(angle==='千年同路'||angle==='桥上留影'||auto&&act(progress)>=.25&&act(progress)<.78))width=1.1
    const shift=portrait?0:comparison*.153
    const field=Math.tan(degToRad(lensAngle*.5))*Math.max(1,width/ratio)*(1+comparison*(portrait?.04:.30))
    camera.fov=Math.min(119,radToDeg(2*Math.atan(field)))
    camera.updateProjectionMatrix()
    if(comparison){
      camera.projectionMatrix.elements[8]+=shift*2
      if(portrait)camera.projectionMatrix.elements[9]-=.278*comparison
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert()
    }
  }
  function resize(){
    // A DPR-3 phone would otherwise allocate two four-sample RGBA16F +
    // depth images, a mirror, and a bloom pyramid at 3–4 million pixels each.
    const pixels=handheld?Math.sqrt(1280000/(innerWidth*innerHeight)):Infinity
    const ratio=Math.min(devicePixelRatio,pixels,renderer.capabilities.maxTextureSize/Math.max(innerWidth,innerHeight))
    renderer.setDrawingBufferSize(innerWidth,innerHeight,ratio)
    camera.aspect=innerWidth/innerHeight
    projection();lens.resize(landscape)
  }
  resize()
  window.addEventListener('resize',resize,options)
  window.addEventListener('keydown',e=>{
    if(!e.altKey&&!e.ctrlKey&&!e.metaKey&&['KeyW','KeyA','KeyS','KeyD','KeyQ','KeyE'].includes(e.code)){
      keys.add(e.code);onroam()
    }
  },options)
  window.addEventListener('keyup',e=>keys.delete(e.code),options)
  function resetClock(){keys.clear();last=performance.now()}
  window.addEventListener('blur',resetClock,options)
  document.addEventListener('visibilitychange',resetClock,options)
  const travel=new T.Vector3(),direction=new T.Vector3(),side=new T.Vector3()
  const move=(positive,negative)=>Number(keys.has(positive))-Number(keys.has(negative))
  function animate(now){
    const dt=Math.max(0,Math.min(.25,(now-last)/1000));last=now
    if(!document.hidden){
      time+=dt
      if(auto){
        if(playing)progress=Math.min(1,progress+dt/view.duration)
        lensAngle=take(progress)
        // The camera climbs through the wet canopy into a clearer air mass.
        if(id==='su'){
          const air=smoothstep(camera.position.y,17,146)
          const distant=progress>=view.reverse
          const local=act(progress)<.25?normalMist:lerp(.012,normalMist,smoothstep(act(progress),.777,.937))
          const terrace=smoothstep(progress,.691,.846)
          scene.fog.density=distant?.000313:lerp(lerp(local,.000512,air),.00056,terrace)
          scene.fog.color.copy(springHaze).lerp(lakeBlue,distant?1:.43*air+.66*terrace*(1-air))
        }
        comparison=id==='pools'?smoothstep(progress,.705,.82):0
        projection()
        if(playing){
          if(progress===1)playing=false
          onframe(progress)
        }
      }else{
        controls.update()
        camera.getWorldDirection(direction)
        side.crossVectors(direction,camera.up).normalize()
        travel.copy(direction).multiplyScalar(move('KeyW','KeyS')).addScaledVector(side,move('KeyD','KeyA'))
        travel.y+=move('KeyE','KeyQ')
        const speed=T.MathUtils.clamp(camera.position.distanceTo(controls.target)*.28,1.48,14)
        travel.multiplyScalar(dt*speed)
        travel.y=Math.max(.24-camera.position.y,travel.y)
        camera.position.add(travel);controls.target.add(travel)
        if(constrain){
          travel.copy(camera.position)
          constrain(previous,camera.position)
          controls.target.add(travel.sub(camera.position).negate())
        }
      }
      previous.copy(camera.position)
      if(id==='su'){
        if(manual)era=lerp(manual.from,manual.to,smoothstep(time,manual.at,manual.at+2.15))
        else era=smoothstep(act(progress),.39,.66)
      }
      const cue=id==='leifeng'&&angle?({枝间望塔:0,借伞:.314,双投桥:.454,夕影亭:.566,落日衔塔:.712,一湖碎金:.963}[angle]??.5):progress
      const changed=landscape.advance(time,dt,camera,act(cue),!auto)
      visitors?.update(camera,era>0)
      if(changed)renderer.shadowMap.needsUpdate=true
      cull(camera,scene.fog.density,changed)
      const subject=camera.position.distanceTo(controls.target)
      // Touching the film to orbit must not instantaneously refocus every
      // leaf in the background. Let the aperture follow the focal distance.
      const macro=id==='lotus'?1-smoothstep(subject,2.14,3.52):0
      const foreground=id==='leifeng'&&(angle==='枝间望塔'||!angle&&progress<.235)
      const portrait=angle==='桥上留影'||angle==='檐下合十'||angle==='借伞'||
        (!angle&&(id==='leifeng'&&progress>=.235&&progress<.368||id==='su'&&act(progress)>=.25&&act(progress)<.777))
      lens.render(scene,landscape,macro?subject:portrait?subject+1.37:0,era,foreground,macro?9.8*macro:3.6)
      details?.update(camera,time)
      syncSound(id==='su'&&(angle==='千年同路'||angle==='桥上留影')?.5:act(progress),era,time)
    }
    frame=requestAnimationFrame(animate)
  }
  function close(){
    cancelAnimationFrame(frame);abort.abort();controls.dispose();visitors?.dispose();details?.dispose();landscape.dispose();lens.dispose()
    renderer.renderLists.dispose()
  }
  try{
    if(id==='su'){
      await lens.prewarm(scene)
      if(signal.aborted){close();return}
    }
    animate(last)
  }catch(error){close();throw error}
  await new Promise(resolve=>requestAnimationFrame(resolve))
  if(signal.aborted){close();return}
  resetClock()
  function resume(){
    auto=true;manual=null;angle='';keys.clear();scene.fog.density=normalMist
  }
  return {
    angles:view.angles,
    act,
    frame(number){
      auto=false;playing=false
      const [cn,,[eye,target,fov]]=view.angles[number]
      angle=cn
      if(cn==='桥上留影'){era=1;manual={from:1,to:1,at:time}}
      const yue=cn==='岳湖望亭',branch=cn==='玉带晴虹'||cn==='东浦分堤'
      scene.fog.color.copy(springHaze).lerp(lakeBlue,yue?1:branch?.66:0)
      scene.fog.density=cn==='千年同路'||cn==='桥上留影'?.012:cn==='双峰插云'?.00022:yue?.000313:branch?.00056:cn==='小瀛洲'?.0012:['荷间一塔','灯舟望塔'].includes(cn)?.00026:normalMist
      // Flush residual orbit damping before setting a fixed photographic mark.
      controls.enableDamping=false;controls.update();controls.enableDamping=true
      camera.position.copy(vector(eye));controls.target.copy(vector(target))
      lensAngle=fov;comparison=cn==='一元之景'?1:0
      projection();controls.update();previous.copy(camera.position)
    },
    period(value){manual={from:era,to:value,at:time}},
    seek(t){resume();progress=t;playing=false},
    play(){resume();playing=true;if(progress===1)progress=0},
    pause(){playing=false},
    roam(){auto=false;playing=false},
    close
  }
}
