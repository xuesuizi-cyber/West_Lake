import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { environment,release } from './environment.js'
import { skyCapture } from './skies.js'
import { fetchAssets,readResource } from './assets.js'
import { optics } from './optics.js'
import { visibility } from './visibility.js'
import { clearance } from './clearance.js'
import { syncSound } from './sound.js'
import { visitorTiles } from './visitorTiles.js'
import { meshStreams } from './meshStreams.js'
import { refinement } from './refinement.js'
import { releaseAfterUpload } from './uploadRelease.js'
import { navigation } from './navigation.js'
import { capability,quality,gpuClock } from './quality.js'
import { geometryLod } from './geometryLod.js'
import views from './views.json'
import lod from './lod.json'
import ladders from './mobileMips.json'

const vector=([x,y,z])=>new T.Vector3(x,z,-y)
const {smoothstep,lerp,radToDeg,degToRad}=T.MathUtils
let renderer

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

function fault(code,message){return Object.assign(new Error(message),{code})}
function display(canvas){
  if(renderer?.domElement===canvas)return renderer
  renderer?.dispose()
  const context=canvas.getContext('webgl2',{powerPreference:'high-performance',antialias:false,alpha:false})
  if(!context)throw fault('WEBGL','WebGL 2 is unavailable')
  const reverse=!!context.getExtension('EXT_clip_control')
  renderer=new T.WebGLRenderer({canvas,context,reversedDepthBuffer:reverse,logarithmicDepthBuffer:!reverse})
  renderer.toneMapping=T.ACESFilmicToneMapping
  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFShadowMap
  renderer.shadowMap.autoUpdate=false
  renderer.info.autoReset=false
  return renderer
}

async function assemble(view,night,resources,signal,entry){
  const loader=new GLTFLoader(resources.manager).setMeshoptDecoder(MeshoptDecoder)
  const closeDecoder=meshStreams(loader,signal,resources.getChunk)
  const fields=Object.values(view.cloth)
  if(view.visitors)fields.push(view.visitors)
  if(view.clearance)fields.push(view.clearance)
  const binary=new T.FileLoader(resources.manager).setResponseType('arraybuffer')
  const [model,sky,ripples,motion]=await Promise.allSettled([
    loader.loadAsync('/lod/'+entry),skyCapture(view,night,resources.manager),
    new T.TextureLoader(resources.manager).loadAsync(__art__['ripples.webp']),
    Promise.all(fields.map(async({file})=>[file,new Float32Array(await binary.loadAsync('/views/'+file))]))
  ]).finally(()=>{closeDecoder();resources.release()})
  const failed=[model,sky,ripples,motion].find(r=>r.status==='rejected')
  if(signal.aborted||failed){
    if(model.value)release(model.value.scene)
    ripples.value?.dispose();sky.value?.dispose()
    signal.throwIfAborted()
    if(failed.reason?.code)throw failed.reason
    throw fault('DECODE',failed.reason?.message||'Could not decode a scene resource')
  }
  return {model:model.value,photo:sky.value,ripples:ripples.value,fields:new Map(motion.value)}
}

export async function loadView(id,canvas,signal,onframe,onroam,report,options){
  const view=views[id],night=id==='moon'||id==='pools'
  const render=display(canvas),gl=render.getContext(),caps=capability(gl)
  const budget=quality(id,caps,options.grade,options.limit),{settings}=budget
  const stats=options.stats
  stats.tier=settings.tier
  settings.stats=stats
  const resources=await fetchAssets(view,night,signal,report,ladders,{handheld:caps.touch||caps.small,settings,stats,lod:lod[id]})
  const {model,photo,ripples,fields}=await assemble(view,night,resources,signal,lod[id].model)
  report(1,1,'setup')
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(38,1,.08,9500)
  camera._reversedDepth=render.capabilities.reversedDepthBuffer
  const ahead=camera.clone(),preview=director(view,ahead,new T.Vector3())
  ahead._reversedDepth=camera._reversedDepth
  const act=t=>view.crossing?t*view.duration/view.crossing:t
  const abort=new AbortController(),events={signal:abort.signal}
  const clock=gpuClock(gl)
  let landscape,visitors,details,geometry,lens,controls,take,cull,normalMist,springHaze
  const lakeBlue=new T.Color(0x7699bf)
  let scheduled=0,progress=0,time=0,auto=true,playing=false,last=performance.now()
  let era=0,manual,angle='',lensAngle=38,comparison=0
  let dirty=true,lastInput=0,frames=0,duration=0,lastPreview=-1,disposed=false,resizeNeeded=false
  let streamTime=0,streamUntil=0
  function scheduleResize(){resizeNeeded=dirty=true}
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
    const pixels=Math.sqrt(settings.pixels/(innerWidth*innerHeight))
    const ratio=Math.min(devicePixelRatio,pixels,caps.maxSize/Math.max(innerWidth,innerHeight))
    render.setDrawingBufferSize(innerWidth,innerHeight,ratio)
    camera.aspect=innerWidth/innerHeight
    projection();lens.resize(landscape)
    dirty=true
  }
  function resetClock(){controls.clear();last=performance.now();budget.reset();dirty=true}
  function pose(dt){
    if(!auto){controls.update(dt);return}
    if(playing)progress=Math.min(1,progress+dt/view.duration)
    lensAngle=take(progress)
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
  }
  function draw(dt){
    time+=dt;pose(dt)
    streamTime=performance.now()*.001
    if(dirty)streamUntil=streamTime+1
    if(id==='su')era=manual?lerp(manual.from,manual.to,smoothstep(time,manual.at,manual.at+2.15)):smoothstep(act(progress),.39,.66)
    const cue=id==='leifeng'&&angle?({枝间望塔:0,借伞:.314,双投桥:.454,夕影亭:.566,落日衔塔:.712,一湖碎金:.963}[angle]??.5):progress
    const changed=landscape.advance(time,dt,camera,act(cue),!auto)
    visitors?.update(camera,era>0)
    if(changed)render.shadowMap.needsUpdate=true
    cull(camera,scene.fog.density,changed)
    const subject=camera.position.distanceTo(controls.target)
    const macro=id==='lotus'?1-smoothstep(subject,2.14,3.52):0
    const foreground=id==='leifeng'&&(angle==='枝间望塔'||!angle&&progress<.235)
    const portrait=angle==='桥上留影'||angle==='檐下合十'||angle==='借伞'||
      (!angle&&(id==='leifeng'&&progress>=.235&&progress<.368||id==='su'&&act(progress)>=.25&&act(progress)<.777))
    render.info.reset()
    lens.render(scene,landscape,macro?subject:portrait?subject+1.37:0,era,foreground,macro?9.8*macro:3.6)
    if(playing&&time-lastPreview>.45){
      ahead.fov=preview(Math.min(1,progress+2.8/view.duration));ahead.aspect=camera.aspect
      ahead.updateProjectionMatrix();ahead.updateMatrixWorld();lastPreview=time
    }
    geometry.update(camera,streamTime,settings.tier,playing?ahead:null)
    details.update(camera,streamTime)
    syncSound(id==='su'&&(angle==='千年同路'||angle==='桥上留影')?.5:act(progress),era,time)
  }
  function captureStats(){
    Object.assign(stats,{gpuMs:clock?.ms,calls:render.info.render.calls,triangles:render.info.render.triangles,
      textures:render.info.memory.textures,width:canvas.width,height:canvas.height,tier:settings.tier,
      targetBytes:lens.stats.targetBytes,textureMiB:settings.textureMiB,geometry:geometry.stats,
      woodland:landscape.forest.stats,detail:details.stats})
  }
  function animate(now){
    if(disposed||signal.aborted)return
    scheduled=requestAnimationFrame(animate)
    if(document.hidden)return
    const input=!auto&&controls.moving()
    const active=playing||input||!!(manual&&time<manual.at+2.15)
    if(!dirty&&!active&&options.frozen()&&streamTime>=streamUntil&&!geometry.pending&&!details.pending&&!visitors?.pending){
      last=now
      return
    }
    if(active||dirty)lastInput=now
    const idle=now-lastInput
    const fps=active||idle<350?settings.fps:idle<5000?30:15
    if(!dirty&&now-last<1000/fps-1.5)return
    settings.moving=input||(!auto&&idle<300)
    const dt=Math.max(0,(now-last)/1000);last=now
    const start=performance.now()
    try{
      if(resizeNeeded){resize();resizeNeeded=false}
      const frozen=options.frozen()&&!active
      const streaming=geometry.pending||details.pending||visitors?.pending
      clock?.begin(start)
      try{draw(frozen?0:Math.min(.25,dt))}finally{clock?.end()}
      if(frozen&&streaming)streamUntil=Math.max(streamUntil,streamTime+.15)
      dirty=false
      const ms=performance.now()-start
      if(!frozen&&budget.observe(dt,Math.max(ms,clock?.ms||0),active))scheduleResize()
      frames++;duration+=dt
      if(duration>=.75){
        captureStats()
        stats.fps=Math.round(frames/duration)
        stats.frameMs=duration*1000/frames
        duration=frames=0;options.tick(stats)
      }
    }catch(error){options.fail(error)}
  }
  function close(){
    if(disposed)return
    disposed=true;signal.removeEventListener('abort',close)
    cancelAnimationFrame(scheduled);abort.abort();clock?.dispose();controls?.dispose()
    visitors?.dispose();details?.dispose();geometry?.dispose();lens?.dispose()
    if(landscape)landscape.dispose()
    else{release(model.scene);photo.dispose();ripples.dispose()}
    render.renderLists.dispose()
    if(render===renderer&&gl.isContextLost()){render.dispose();renderer=null}
  }
  function resume(){
    auto=true;manual=null;angle='';resetClock();scene.fog.density=normalMist
  }
  function snapshot(){
    return {progress,time,auto,playing,era,angle,lensAngle,comparison,position:camera.position.toArray(),target:controls.target.toArray(),
      fog:scene.fog.color.toArray(),density:scene.fog.density}
  }
  function restore(s){
    progress=s.progress;time=s.time;era=s.era
    if(s.auto)return
    auto=false;angle=s.angle;lensAngle=s.lensAngle;comparison=s.comparison
    camera.position.fromArray(s.position);controls.target.fromArray(s.target);camera.lookAt(controls.target)
    scene.fog.color.fromArray(s.fog);scene.fog.density=s.density
    manual={from:era,to:era,at:time};controls.sync()
  }
  try{
    signal.throwIfAborted()
    landscape=environment(id,scene,model.scene,vector(view.sun).normalize(),view,photo,ripples,fields,settings)
    lens=optics(render,camera,id,settings)
    controls=navigation(camera,canvas,onroam,view.clearance&&clearance(fields.get(view.clearance.file)))
    controls.setMode(options.navigation)
    take=director(view,camera,controls.target)
    normalMist=scene.fog.density;springHaze=scene.fog.color.clone()
    visitors=view.visitors?visitorTiles(model.scene,render,settings):null
    details=refinement(render,model,resources,signal,settings,photo,view)
    geometry=geometryLod(model,render,signal,(url,size,signal)=>readResource(url,size,signal,{stats}),landscape.forest)
    cull=visibility(model.scene,landscape.shadow)
    releaseAfterUpload(model.scene)
    // The parser's promises otherwise retain every decoded bufferView even
    // after the static attributes have been transferred to WebGL.
    model.parser.cache.removeAll()
    model.parser.associations.clear()
    model.parser=null
    signal.addEventListener('abort',close,{once:true})
    render.shadowMap.needsUpdate=true
    if(options.resume)restore(options.resume)
    pose(0);resize()
    window.addEventListener('resize',scheduleResize,events)
    window.addEventListener('blur',resetClock,events)
    document.addEventListener('visibilitychange',resetClock,events)
    report(1,1,'compile')
    if(id==='su')await lens.prewarm(scene,signal)
    signal.throwIfAborted()
    report(1,1,'render')
    draw(0)
    await new Promise(resolve=>requestAnimationFrame(resolve))
    signal.throwIfAborted()
    if(gl.isContextLost())throw fault('CONTEXT','WebGL context lost')
    const error=gl.getError()
    if(error===gl.OUT_OF_MEMORY)throw fault('CONTEXT','Insufficient graphics memory')
    if(error!==gl.NO_ERROR)throw fault('RENDER','WebGL error '+error)
    resetClock();scheduled=requestAnimationFrame(animate)
    captureStats()
    report(1,1,'ready')
  }catch(error){close();throw error}
  return {
    angles:view.angles,act,snapshot,settings,
    refresh:resetClock,
    setQuality(value){budget.select(value);scheduleResize()},
    setMode(value){controls.setMode(value);dirty=true},
    frame(number){
      auto=false;playing=false
      const [cn,,[eye,target,fov]]=view.angles[number]
      angle=cn
      if(cn==='桥上留影'){era=1;manual={from:1,to:1,at:time}}
      const yue=cn==='岳湖望亭',branch=cn==='玉带晴虹'||cn==='东浦分堤'
      scene.fog.color.copy(springHaze).lerp(lakeBlue,yue?1:branch?.66:0)
      scene.fog.density=cn==='千年同路'||cn==='桥上留影'?.012:cn==='双峰插云'?.00022:yue?.000313:branch?.00056:cn==='小瀛洲'?.0012:['荷间一塔','灯舟望塔'].includes(cn)?.00026:normalMist
      camera.position.copy(vector(eye));controls.target.copy(vector(target));camera.lookAt(controls.target)
      lensAngle=fov;comparison=cn==='一元之景'?1:0
      projection();controls.sync();budget.reset();dirty=true
    },
    period(value){manual={from:era,to:value,at:time};dirty=true},
    seek(t){resume();progress=t;playing=false;pose(0)},
    play(){resume();playing=true;if(progress===1)progress=0},
    pause(){playing=false;dirty=true},
    roam(){if(auto)controls.sync();auto=false;playing=false;dirty=true},
    close
  }
}
