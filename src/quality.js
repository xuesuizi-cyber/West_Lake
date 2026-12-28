// Input hardware, display density and GPU capacity are independent. These
// budgets cover *additional* mip storage, not total device or driver memory.
export const grades=['eco','balanced','high','ultra']
const profiles=[
  {pixels:720000,textureMiB:96,shadowSize:1024,msaa:0,reflectionScale:.35,reflectionHz:15},
  {pixels:1440000,textureMiB:256,shadowSize:2048,msaa:0,reflectionScale:.5,reflectionHz:20},
  {pixels:2560000,textureMiB:512,shadowSize:2048,msaa:2,reflectionScale:.75,reflectionHz:30},
  {pixels:8294400,textureMiB:1536,shadowSize:4096,msaa:4,reflectionScale:1,reflectionHz:60}
]

export function preferences(storage,key,value){
  try{
    const store=globalThis[storage]
    if(!store)return null
    if(value===undefined)return store.getItem(key)
    if(value===null)store.removeItem(key)
    else store.setItem(key,value)
  }catch(e){
    if(!['SecurityError','QuotaExceededError','InvalidStateError'].includes(e.name))throw e
    return null
  }
}

export function capability(gl){
  const maxSize=Math.min(gl.getParameter(gl.MAX_TEXTURE_SIZE),gl.getParameter(gl.MAX_RENDERBUFFER_SIZE))
  const info=gl.getExtension('WEBGL_debug_renderer_info')
  const device=info?gl.getParameter(info.UNMASKED_RENDERER_WEBGL):''
  const software=/llvmpipe|swiftshader|software rasterizer|softpipe|microsoft basic render/i.test(device)
  const touch=matchMedia('(pointer: coarse)').matches||navigator.maxTouchPoints>1
  const memory=navigator.deviceMemory, threads=navigator.hardwareConcurrency||4
  const small=memory<=4||maxSize<8192||threads<4
  const floatTargets=!!(gl.getExtension('EXT_color_buffer_float')||gl.getExtension('EXT_color_buffer_half_float'))
  const preferred=/apple|radeon|geforce|nvidia/i.test(device)||threads>=8
  const ceiling=software||!floatTargets?0:small?1:3
  const initial=Math.min(ceiling,small?0:preferred&&!touch?2:1)
  const format=floatTargets?gl.RGBA16F:gl.RGBA8
  const samples=gl.getInternalformatParameter(gl.RENDERBUFFER,format,gl.SAMPLES)
  return {initial,ceiling,touch,small,software,maxSize,floatTargets,samples:Array.from(samples||[])}
}

// Evaluate windows rather than single frames. Driver warm-up, camera cuts,
// background tabs and the first frame after a resize are not benchmarks.
export function quality(id,caps,choice='auto',safeLimit=3){
  const historyKey=`west-lake:quality:2:${id}`
  const previous=preferences('localStorage',historyKey)
  let tier,scale=1,slow=0,fast=0,settled=0,frames=0,sum=0,elapsed=0,hold=1.8
  const limit=Math.min(caps.ceiling,safeLimit)
  const settings={floatTargets:caps.floatTargets,moving:false,touch:caps.touch}
  function apply(){
    const spec=profiles[tier]
    Object.assign(settings,spec,{tier,post:tier,auto:choice==='auto',scale})
    settings.msaa=Math.max(0,...caps.samples.filter(x=>x<=spec.msaa))
    settings.shadowSize=Math.min(spec.shadowSize,caps.maxSize)
    if(choice==='ultra'&&tier===3)settings.pixels=Infinity
    if(caps.touch||caps.small){
      settings.textureMiB=Math.min(spec.textureMiB,[96,128,224,448][tier])
      if(settings.auto)settings.pixels=Math.min(spec.pixels,[720000,1280000,1920000,3900000][tier])
    }
    settings.pixels*=scale*scale
    settings.fps=tier<=1?30:60
    slow=fast=settled=frames=sum=elapsed=0
    hold=1.8
  }
  function select(mode){
    choice=mode
    const requested=grades.indexOf(mode)
    if(requested>=0)tier=Math.min(requested,limit)
    else tier=Math.min(limit,previous!==null&&previous!==undefined&&/^[0-3]$/.test(previous)?+previous:caps.initial)
    scale=1;apply()
  }
  select(choice)
  function observe(dt,ms,active){
    if(!settings.auto||dt<=0||dt>.35||!Number.isFinite(ms))return false
    if(hold>0){hold-=dt;return false}
    elapsed+=dt;frames++;sum+=ms
    if(elapsed<1)return false
    const mean=sum/frames,interval=elapsed*1000/frames
    frames=sum=elapsed=0
    // A VSync-limited 30 Hz display is not evidence of a slow GPU. Use
    // measured GPU/CPU cost when available, otherwise allow 30 fps to hold.
    slow=mean>32||(active&&interval>42)?slow+1:0
    fast=mean<18&&(!active||interval<36)?fast+1:0
    if(++settled===6)preferences('localStorage',historyKey,String(tier))
    if(slow>=2){
      if(scale>.8)scale=.78
      else if(tier>0){tier--;scale=1}
      else return false
    }else if(fast>=5){
      if(scale<1)scale=1
      else if(tier<limit)tier++
      else return false
    }else return false
    apply();return true
  }
  return {settings,select,observe,reset(){frames=sum=elapsed=slow=fast=0;hold=1.8}}
}

// Never wait synchronously on the GPU. Sample one full frame, including
// mirror and post passes, every half second when timer queries are supported.
export function gpuClock(gl){
  const ext=gl.getExtension('EXT_disjoint_timer_query_webgl2')
  if(!ext)return null
  let query=null,running=false,next=0
  return {
    ms:null,
    begin(now){
      if(query){
        if(!gl.getQueryParameter(query,gl.QUERY_RESULT_AVAILABLE))return
        this.ms=gl.getParameter(ext.GPU_DISJOINT_EXT)?null:gl.getQueryParameter(query,gl.QUERY_RESULT)/1e6
        gl.deleteQuery(query);query=null
      }
      if(now<next)return
      next=now+500;query=gl.createQuery()
      if(query){gl.beginQuery(ext.TIME_ELAPSED_EXT,query);running=true}
    },
    end(){if(running){gl.endQuery(ext.TIME_ELAPSED_EXT);running=false}},
    dispose(){this.end();if(query)gl.deleteQuery(query)}
  }
}
