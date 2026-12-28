import { MathUtils, Spherical, Vector3 } from 'three'

const { clamp }=MathUtils
const floor=.24
const movement=new Set(['KeyW','KeyA','KeyS','KeyD','KeyQ','KeyE'])
const shift=code=>code==='ShiftLeft'||code==='ShiftRight'
const take=(value,fraction)=>Math.abs(value)*(1-fraction)<1e-5?value:value*fraction

export function navigation(camera,canvas,onroam,constrain){
  const doc=canvas.ownerDocument,win=doc.defaultView
  const listeners=new AbortController(),options={signal:listeners.signal}
  const touchAction=canvas.style.touchAction
  canvas.style.touchAction='none'
  const keys=new Set(),pointers=new Map()
  const eye=camera.position,target=new Vector3(),sphere=new Spherical()
  const velocity=new Vector3(),desired=new Vector3(),travel=new Vector3(),end=new Vector3()
  const forward=new Vector3(),right=new Vector3(),up=new Vector3()
  let orbit=false,yaw=0,pitch=0,panX=0,panY=0,zoom=0

  function travelling(){
    return keys.size>Number(keys.has('ShiftLeft'))+Number(keys.has('ShiftRight'))||velocity.lengthSq()>0
  }
  function moving(){
    return yaw!==0||pitch!==0||panX!==0||panY!==0||zoom!==0||travelling()
  }
  function clear(){
    for(const id of pointers.keys())if(canvas.hasPointerCapture(id))canvas.releasePointerCapture(id)
    keys.clear();pointers.clear()
    velocity.set(0,0,0)
    yaw=pitch=panX=panY=zoom=0
  }
  function dispose(){
    listeners.abort();clear()
    canvas.style.touchAction=touchAction
  }
  function setMode(name){
    if(name!=='flight'&&name!=='orbit')throw new RangeError('Unknown navigation mode: '+name)
    if(orbit===(name==='orbit'))return
    clear();orbit=name==='orbit'
  }

  function ui(element){
    return element!==canvas&&(element.isContentEditable||element.closest?.('input,select,textarea,a,button,[role="button"],[role="slider"],dialog,[popover]')&&!element.closest('#places button'))
  }
  function start(){
    // Entering roam can synchronously sync the shot. Add input only after
    // that transition, and keep both physical Shift keys across it.
    const left=keys.has('ShiftLeft'),right=keys.has('ShiftRight')
    onroam()
    if(left)keys.add('ShiftLeft')
    if(right)keys.add('ShiftRight')
  }
  win.addEventListener('keydown',e=>{
    if(e.defaultPrevented||e.repeat||e.isComposing||e.altKey||e.ctrlKey||e.metaKey||ui(e.target))return
    if(shift(e.code))keys.add(e.code)
    if(!movement.has(e.code))return
    start()
    keys.add(e.code)
    e.preventDefault()
  },options)
  win.addEventListener('keyup',e=>keys.delete(e.code),options)
  win.addEventListener('blur',clear,options)
  doc.addEventListener('visibilitychange',clear,options)
  doc.addEventListener('focusin',e=>{if(ui(e.target))clear()},options)

  canvas.addEventListener('contextmenu',e=>e.preventDefault(),options)
  canvas.addEventListener('pointerdown',e=>{
    if(e.button!==0&&e.button!==2||pointers.size===2)return
    start()
    canvas.focus({preventScroll:true})
    canvas.setPointerCapture(e.pointerId)
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY,pan:e.button===2})
  },options)
  function release(e){pointers.delete(e.pointerId)}
  canvas.addEventListener('pointerup',release,options)
  canvas.addEventListener('pointercancel',release,options)
  canvas.addEventListener('lostpointercapture',release,options)
  // Angular gain per CSS pixel, independent of the render resolution, DPR
  // and viewport height. Narrow film lenses need finer pointing control.
  const sensitivity=()=>.0028*clamp(camera.getEffectiveFOV()/38,.25,1.65)
  canvas.addEventListener('pointermove',e=>{
    const point=pointers.get(e.pointerId)
    if(!point)return
    const dx=e.clientX-point.x,dy=e.clientY-point.y,gain=sensitivity()
    if(pointers.size===2){
      // The two current positions are the baseline; adding/removing a finger
      // changes neither the accumulated pan nor the remaining finger's origin.
      for(const other of pointers.values())if(other!==point){
        const before=Math.hypot(point.x-other.x,point.y-other.y)
        const after=Math.hypot(e.clientX-other.x,e.clientY-other.y)
        zoom+=Math.log(Math.max(12,after)/Math.max(12,before))
      }
      panX-=dx*gain*.5;panY+=dy*gain*.5
    }else if(point.pan){
      panX-=dx*gain;panY+=dy*gain
    }else{
      yaw-=dx*gain;pitch-=dy*gain
    }
    point.x=e.clientX;point.y=e.clientY
  },options)
  canvas.addEventListener('wheel',e=>{
    if(!e.deltaY)return
    e.preventDefault();start()
    const unit=e.deltaMode===1?16:e.deltaMode===2?800:1
    zoom-=clamp(e.deltaY*unit*.0016,-.75,.75)
  },{...options,passive:false})

  function speed(){
    // Walking pace near the water, then a continuous climb to aerial speed.
    // A nearby roof, wall or terrace limits speed even high above the lake.
    const open=Math.min(64,2+.45*Math.max(0,eye.y-1.7))
    const gap=constrain?.distance?.(eye,10)??10
    return Math.min(open,1.15+gap*(.85+.55*gap))
  }

  function rotate(dx,dy){
    sphere.setFromVector3(end.subVectors(eye,target))
    const radius=sphere.radius
    if(!radius)return
    const limit=orbit?Math.acos(clamp((floor-target.y)/radius,-1,1)):Math.PI
    dy=clamp(sphere.phi+dy,1e-6,Math.min(Math.PI-1e-6,limit))-sphere.phi
    if(!orbit){
      sphere.theta+=dx;sphere.phi+=dy
      target.copy(eye).sub(end.setFromSpherical(sphere))
    }else{
      // Sweep the arc, not just its chord. Keep chord error small relative
      // to the lens clearance even with a distant photographic subject.
      const steps=constrain?Math.max(1,Math.ceil((Math.abs(dx)+Math.abs(dy))*Math.sqrt(radius/.16))):1
      const theta=sphere.theta,phi=sphere.phi
      for(let i=1;i<=steps;i++){
        sphere.set(radius,phi+dy*i/steps,theta+dx*i/steps)
        end.setFromSpherical(sphere).add(target)
        end.y=Math.max(floor,end.y)
        const blocked=constrain?.(eye,end,false)===false
        eye.copy(end)
        if(blocked)break
      }
    }
    camera.lookAt(target)
  }
  function translate(delta){
    if(!delta.lengthSq())return
    end.addVectors(eye,delta)
    end.y=Math.max(floor,end.y)
    constrain?.(eye,end)
    target.add(travel.subVectors(end,eye))
    eye.copy(end)
  }
  function dolly(amount,pace){
    if(!orbit){
      translate(travel.copy(forward).multiplyScalar(amount*pace*1.5))
      return
    }
    const distance=eye.distanceTo(target)
    const limit=Math.abs(amount)*pace*4
    let step=clamp(distance-clamp(distance*Math.exp(-amount),.42,3600),-limit,limit)
    if(forward.y<0)step=Math.min(step,(floor-eye.y)/forward.y)
    if(forward.y>0)step=Math.max(step,(floor-eye.y)/forward.y)
    end.copy(eye).addScaledVector(forward,step)
    end.y=Math.max(floor,end.y)
    constrain?.(eye,end,false)
    eye.copy(end)
  }

  const axis=(a,b)=>Number(keys.has(a))-Number(keys.has(b))
  function update(dt){
    if(!(dt>0)||!moving())return
    // Bound acceleration and proximity sampling intervals on slow frames.
    const steps=Math.ceil(dt*60)
    for(let i=0;i<steps;i++)advance(dt/steps)
  }
  function advance(dt){
    // Consume the final tiny tail entirely, so the final angle/distance is
    // independent of how many frames carried the gesture.
    const fraction=1-Math.exp(-24*dt)
    if(yaw||pitch){
      const x=take(yaw,fraction),y=take(pitch,fraction)
      yaw-=x;pitch-=y
      rotate(x,y)
    }
    if(!panX&&!panY&&!zoom&&!travelling())return
    const pace=speed()
    forward.set(0,0,-1).applyQuaternion(camera.quaternion)
    right.set(1,0,0).applyQuaternion(camera.quaternion)
    if(panX||panY){
      const x=take(panX,fraction),y=take(panY,fraction)
      panX-=x;panY-=y
      up.set(0,1,0).applyQuaternion(camera.quaternion)
      const scale=orbit?Math.min(eye.distanceTo(target),pace*4):pace
      translate(travel.copy(right).multiplyScalar(x*scale).addScaledVector(up,y*scale))
    }
    if(zoom){
      const amount=take(zoom,fraction)
      zoom-=amount;dolly(amount,pace)
    }
    desired.copy(forward).multiplyScalar(axis('KeyW','KeyS')).addScaledVector(right,axis('KeyD','KeyA'))
    desired.y+=axis('KeyE','KeyQ')
    if(!desired.lengthSq()&&!velocity.lengthSq())return
    const sprint=keys.has('ShiftLeft')||keys.has('ShiftRight')
    desired.setLength(pace*(sprint?3:1))
    // Ease into the waterline without slowing parallel travel or ascent.
    desired.y=Math.max(desired.y,-.25-5*Math.max(0,eye.y-floor))
    // Integrate the exponential velocity analytically, including the coast
    // after keyup. No per-frame acceleration or unbounded idle drift.
    const rate=desired.lengthSq()?10:16,blend=1-Math.exp(-rate*dt)
    travel.subVectors(velocity,desired).multiplyScalar(blend/rate).addScaledVector(desired,dt)
    velocity.lerp(desired,blend)
    if(velocity.lengthSq()<1e-6)velocity.set(0,0,0)
    translate(travel)
  }
  // No cached pose: the director and photographic marks own both vectors
  // until they hand off to the first actual movement.
  return {target,sync:clear,update,clear,dispose,setMode,moving}
}
