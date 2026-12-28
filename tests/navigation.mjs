import assert from 'node:assert/strict'
import test from 'node:test'
import { PerspectiveCamera, Vector3 } from 'three'
import { navigation } from '../src/navigation.js'
import { clearance } from '../src/clearance.js'

function rig({height=2,distance=6,fov=38,solids}={}){
  const camera=new PerspectiveCamera(fov,1,.08,9500)
  const win=new EventTarget(),doc=new EventTarget(),canvas=new EventTarget()
  const captured=new Set()
  doc.defaultView=win
  Object.assign(canvas,{ownerDocument:doc,style:{touchAction:'auto'},focus(){},
    setPointerCapture:id=>captured.add(id),hasPointerCapture:id=>captured.has(id),releasePointerCapture:id=>captured.delete(id)})
  let roaming=false
  const controls=navigation(camera,canvas,()=>{
    if(!roaming){controls.sync();roaming=true}
  },solids&&clearance(solids))
  const eye=camera.position.set(0,height,distance),target=controls.target.set(0,height,0)
  camera.lookAt(target)
  const emit=(el,type,data)=>el.dispatchEvent(Object.assign(new Event(type,{cancelable:true}),data))
  const key=(code,down=true,extra)=>emit(win,down?'keydown':'keyup',{code,...extra})
  const pointer=(action,x,y,id=1,button=0)=>emit(canvas,'pointer'+action,{clientX:x,clientY:y,pointerId:id,button})
  function drag(x,y,button=0){
    pointer('down',300,250,1,button);pointer('move',300+x,250+y);pointer('up',300+x,250+y)
  }
  const wheel=deltaY=>emit(canvas,'wheel',{deltaY,deltaMode:0})
  const tick=(seconds=1,hz=60)=>{
    for(let i=0;i<Math.round(seconds*hz);i++)controls.update(1/hz)
  }
  return {camera,eye,target,controls,canvas,win,doc,key,pointer,drag,wheel,tick}
}

const near=(a,b,tolerance=1e-8)=>assert.ok(Math.abs(a-b)<tolerance,`${a} not close to ${b}`)

test('shot handoff and mode changes discard inertia without reorienting or dollying',()=>{
  const {eye,target,camera,controls,tick,drag,key,pointer}=rig()
  drag(100,40);key('KeyW');tick(.1)
  eye.set(302,49,-3);target.set(-1180,0,46);camera.lookAt(target)
  const pose=camera.quaternion.clone()
  controls.sync();tick();pointer('down',870,250);tick();controls.setMode('orbit');tick()
  assert.deepEqual(eye.toArray(),[302,49,-3]);assert.deepEqual(target.toArray(),[-1180,0,46])
  assert.ok(pose.equals(camera.quaternion));assert.equal(controls.moving(),false)
})

test('flight turns in place even with Shift held, orbit turns around the fixed mark',()=>{
  const {eye,target,key,drag,controls,tick}=rig()
  key('ShiftLeft');drag(100,0);tick()
  assert.deepEqual(eye.toArray(),[0,2,6]);assert.ok(target.x>1)
  near(eye.distanceTo(target),6)
  const mark=target.clone()
  controls.setMode('orbit');drag(100,0);tick()
  assert.ok(eye.x<0);assert.ok(target.equals(mark));near(eye.distanceTo(target),6)
  assert.equal(controls.moving(),false)
})

test('drag angles depend on lens, not canvas height, refresh rate or focal distance',()=>{
  function angle(fov,height,rate,distance){
    const r=rig({fov,distance});r.canvas.clientHeight=height
    r.drag(100,0);r.tick(1,rate)
    return Math.atan2(r.target.x,r.eye.z-r.target.z)
  }
  const normal=angle(38,720,30,1)
  near(normal,angle(38,2000,144,1500));assert.ok(angle(19,720,30,1)<normal)
})

test('normalized movement, both Shift keys, analytical acceleration and a finite coast',()=>{
  function run(keys,hz){
    const r=rig(),start=r.eye.clone()
    keys.forEach(k=>r.key(k));r.tick(1,hz)
    keys.forEach(k=>r.key(k,false));const held=start.distanceTo(r.eye)
    r.tick(1,hz);assert.equal(r.controls.moving(),false)
    assert.ok(start.distanceTo(r.eye)>held)
    return held
  }
  const walk=run(['KeyW'],30)
  near(walk,run(['KeyW','KeyD'],144));near(walk*3,run(['ShiftRight','KeyW'],60))
  near(walk*3,run(['ShiftLeft','KeyW'],120))
  const r=rig();r.key('ShiftLeft');r.key('ShiftRight');r.key('KeyW');r.key('ShiftLeft',false);r.tick()
  near(6-r.eye.z,walk*3)
})

test('roaming slows near structures at altitude, and respects the waterline',()=>{
  const indoor=rig({height:100,solids:[1,0,100,1,0,.2,40,2]}),ground=rig(),air=rig({height:100})
  for(const r of [indoor,ground,air]){r.key('KeyW');r.tick()}
  assert.ok(air.eye.z<ground.eye.z&&ground.eye.z<indoor.eye.z)
  ground.controls.clear();ground.key('KeyQ');ground.tick(3);near(ground.eye.y,.24)
  ground.controls.clear();ground.key('KeyE');ground.tick(1);assert.ok(ground.eye.y>1)
})

test('thin walls block sprint, pan and dolly; tangent translation still slides',()=>{
  const solids=[0,-5,2,1,0,10,.01,3]
  for(const orbit of [false,true]){
    const r=rig({solids});if(orbit)r.controls.setMode('orbit')
    for(let i=0;i<20;i++)r.wheel(-800)
    r.tick();near(r.eye.z,5.28,.001)
    r.key('ShiftRight');r.key('KeyW');r.key('KeyD');r.tick()
    assert.ok(r.eye.z>=5.28&&r.eye.x>1)
  }
  const side=rig({solids:[-1,-6,2,1,0,.01,5,3]})
  side.drag(2000,0,2);side.tick();near(side.eye.x,-.72,.001);near(side.target.x,side.eye.x)
})

test('orbit sweeps the arc through a thin post and never dips below water',()=>{
  const r=rig({solids:[-Math.sqrt(18),-Math.sqrt(18),2,1,0,.03,.03,2]})
  r.controls.setMode('orbit');r.drag(900,0);r.tick()
  assert.ok(r.eye.x< -3&&r.eye.z>4);assert.deepEqual(r.target.toArray(),[0,2,0])
  r.drag(0,-1000);r.tick();assert.ok(r.eye.y>=.24)
  assert.ok(r.camera.getWorldDirection(new Vector3()).dot(r.target.clone().sub(r.eye).normalize())>.999999)
})

test('adding, moving and lifting a second finger does not inject a turn or false pan',()=>{
  const r=rig();r.pointer('down',50,50);r.pointer('down',250,50,2);r.tick()
  assert.deepEqual(r.eye.toArray(),[0,2,6])
  r.pointer('move',20,50);r.pointer('move',280,50,2);r.tick()
  near(r.eye.x,0);assert.ok(r.eye.z<6)
  r.pointer('up',20,50);r.pointer('move',280,50,2);r.tick();near(r.target.x,0)
  r.pointer('move',290,50,2);r.tick();assert.ok(r.target.x>0&&r.target.x<.2)
})

test('two-finger translation moves camera and mark together without a phantom pinch',()=>{
  const r=rig()
  r.pointer('down',50,50);r.pointer('down',250,50,2)
  r.pointer('move',70,70);r.pointer('move',270,70,2);r.tick()
  assert.ok(r.eye.x<0&&r.eye.y>2);near(r.eye.z,6)
  near(r.target.x,r.eye.x);near(r.target.y,r.eye.y)
})

test('taking over a shot by dragging preserves a held sprint modifier',()=>{
  const r=rig()
  r.key('ShiftRight');r.drag(20,0);r.tick()
  r.win.closest=selector=>selector.includes('button')
  r.key('KeyW');r.tick()
  assert.ok(r.eye.distanceTo(new Vector3(0,2,6))>5)
})

test('focus loss cancels held input, UI shortcuts and unpressed hover do not move, disposal detaches',()=>{
  const r=rig()
  r.pointer('move',250,60);r.key('KeyW',true,{metaKey:true});r.key('KeyW',true,{isComposing:true})
  r.win.isContentEditable=true;r.key('KeyW');r.win.isContentEditable=false
  r.win.closest=selector=>selector.includes('button')&&!selector.includes('#places')
  r.key('KeyD');r.win.closest=null;r.tick();assert.deepEqual(r.eye.toArray(),[0,2,6])
  r.key('KeyW');r.pointer('down',1,1);r.tick(.2);const mark=r.eye.clone()
  r.win.dispatchEvent(new Event('blur'));r.pointer('move',100,100);r.tick();assert.ok(mark.equals(r.eye))
  r.key('KeyE');r.doc.dispatchEvent(new Event('visibilitychange'));r.tick();assert.ok(mark.equals(r.eye))
  r.controls.dispose();r.drag(80,90);r.wheel(-100);r.key('KeyW');r.tick()
  assert.ok(mark.equals(r.eye));assert.equal(r.controls.moving(),false);assert.equal(r.canvas.style.touchAction,'auto')
})
