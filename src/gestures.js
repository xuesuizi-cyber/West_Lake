import * as T from 'three'
import { sampleMotion } from './eraCast.js'

// All choreography uses the tailor's standing frame (metres, Z up, facing
// -Y). Conjugate the joint palette once per frame, not once per vertex.
const V=T.Vector3, M=T.Matrix4
const {sin,cos,PI}=Math
const zAxis=new V(0,0,1), shaft=new V(1,-.314,-.80).normalize()
const rotation=new T.Euler(0,0,0,'ZYX'), q=new T.Quaternion()
const temp=new V(), delta=new V(), turn=new M()
function ease(t,a,b){
  const f=T.MathUtils.clamp((t-a)/(b-a),0,1)
  return f*f*(3-2*f)
}
function hold(t,a,b,c,d){return ease(t,a,b)*(1-ease(t,c,d))}

// A rigid map that carries the pivot to pivot + displacement. Only translation
// and rotation, even for the raised cups and both grips of the scull.
function hinge(out,pitch,lean,yaw,pivot,dx=0,dy=0,dz=0){
  out.makeRotationFromEuler(rotation.set(pitch,lean,yaw))
  temp.copy(pivot).applyMatrix4(out)
  return out.setPosition(pivot.x+dx-temp.x,pivot.y+dy-temp.y,pivot.z+dz-temp.z)
}

// Same clock as the 4.5 + 12n s attack in the audio track. The beam picks
// up speed through the downswing, rebounds sharply, then rings down freely.
function strike(t){
  const u=(t+7.5)%12
  if(u<7)return .020*Math.exp(-1.67*u)*cos(6.6*u)
  if(u<10.92)return -.072*ease(u,8.35,10.92)
  return -.072+.092*(1-cos((u-10.92)*PI/2.16))
}

// Pattern landmarks from sleeves._pose. The wrist of a closed grip is
// offset from the object's centre in the dorsal and metacarpal directions.
function landmarks(role,s,seated,keeper){
  if(keeper)return [new V(.239*s,-.071,1.118),new V(.108*s,-.270,1.245).divideScalar(.987).add(new V(0,.065,.023/.987+.018))]
  if(role==='monk')return [new V(.218*s,-.122+.015*s,1.092-.015*s),new V(.027*s,-.295,1.228)]
  if(role==='bai')return s>0?[new V(.22,-.164,1.106),accept]:[new V(-.221,-.094,1.09),lapel]
  if(role==='boatman'){
    const x=.14*s, dorsal=zAxis.clone().addScaledVector(shaft,-shaft.z).normalize()
    const wrist=new V(x,-.379-.314*x,1.18-.80*x)
      .addScaledVector(dorsal,.035+.014*(x+.246)/1.663)
      .addScaledVector(temp.crossVectors(dorsal,shaft),.065)
    return [new V(.235*s,-.114,1.128-.053*s),wrist]
  }
  if(role==='xu')return s>0?[new V(.265,-.106,1.108),new V(.261,-.265,1.341)]:[new V(-.246,-.032,1.074),sash]
  if(seated){
    if(s===1)return [new V(.251,-.143,1.146),new V(.14932,-.32676,role==='scholar'?1.389:1.270)]
    return [new V(-.245,-.037,1.105),new V(-.185,-.249,1.036)]
  }
  return [new V(.240*s,.009,1.084),new V(.233*s,-.174,.906)]
}

// Aim each arm between a breathing shoulder and a constrained wrist. Project
// the elbow pole onto the solution circle of the two bone lengths. A slight
// residual stretch is distributed over the cloth when a grip is fully extended.
function limb(role,s,seated,keeper,joints){
  const base=s<0?3:6, hand=joints[base+2]
  const shoulder=new V((role==='bai' ? .166 : .178)*s,.002,1.355)
  const [elbow,wrist]=landmarks(role,s,seated,keeper)
  const upper=elbow.clone().sub(shoulder), lower=wrist.clone().sub(elbow)
  const a=upper.lengthSq(), b=lower.lengthSq()
  upper.normalize();lower.normalize()
  const root=new V(), end=new V(), pole=new V(), axis=new V()
  function segment(out,rest,direction,from,to){
    q.setFromUnitVectors(direction,delta.copy(to).sub(from).normalize())
    out.makeRotationFromQuaternion(q).setPosition(temp.copy(rest).applyQuaternion(q).negate().add(from))
  }
  return ()=>{
    root.copy(shoulder).applyMatrix4(joints[1])
    end.copy(wrist).applyMatrix4(hand)
    const distance=axis.copy(end).sub(root).length()
    axis.divideScalar(distance)
    const along=(a-b+distance*distance)/(2*distance)
    pole.copy(elbow).applyMatrix4(joints[1]).sub(root)
    pole.addScaledVector(axis,-pole.dot(axis)).normalize()
    pole.multiplyScalar(Math.sqrt(Math.max(0,a-along*along))).addScaledVector(axis,along).add(root)
    segment(joints[base],shoulder,upper,root,pole)
    segment(joints[base+1],elbow,lower,pole,end)
  }
}

const waist=new V(0,0,.93), neck=new V(0,-.018,1.47)
const prayer=new V(0,-.295,1.228), parasol=new V(.23,-.33,1.341)
const accept=new V(.17,-.406,1.18),lapel=new V(-.096,-.257,1.151),sash=new V(-.116,-.221,1.024)
const pin=new V(.51,-.53914,.772)
const bellPivot=new V(-3.87,-.37,5.65).divideScalar(.987)
const hangingL=new V(-.18,0,1.355), hangingR=new V(.18,0,1.355)
const sipEdge=new V(.086,-.334,1.436), lip=new V(0,-.119,1.522)

function actor(group,role,seated,keeper){
  const boat=role==='boatman', monk=role==='monk', scholar=role==='scholar'
  const frame=new M().makeRotationX(-PI/2)
  if(boat)frame.multiply(new M().makeRotationZ(-PI/2).setPosition(-1.88,0,.260))
  if(seated)frame.multiply(new M().makeTranslation(0,0,-.457))
  const inverse=frame.clone().invert()
  const joints=Array.from({length:12},()=>new M())
  const [,body,head,,,left,,,right,oar,skirt,lid]=joints
  const solveL=limb(role,-1,seated,keeper,joints), solveR=limb(role,1,seated,keeper,joints)
  const p=group.position
  const seed=(Math.abs(p.x*1.073+p.z*.527+p.y*.87)%1)*2*PI
  const eyeZ=1.47+(role==='bai' ? .113 : role==='guest' ? .12 : monk ? .121 : .1205)-.0015
  const edge=sipEdge.clone();if(!scholar)edge.z-=.119
  const captured=new Float64Array(24)
  const variants=new Map()
  const palette={value:joints}
  group.traverse(mesh=>{
    if(!mesh.isMesh||!mesh.geometry.hasAttribute('_gesture'))return
    const source=mesh.material
    if(!variants.has(source))variants.set(source,skin(source,palette))
    mesh.material=variants.get(source)
    if(mesh.castShadow)mesh.customDepthMaterial=skin(new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking}),palette)
    // Rest-pose boxes for isolated fingers and the oar blade are too small.
    const geometry=mesh.geometry
    if(!geometry.boundingSphere)geometry.computeBoundingSphere()
    geometry.boundingSphere.radius+=(boat||keeper) ? .54 : .46
  })
  return (t,angle,cue)=>{
    const beat=t*(1.36+.035*seed)+seed
    const breath=sin(beat)+.19*sin(beat*2-.5)
    const drift=sin(.52*t+seed), glance=sin(.73*t+seed*.79)
    let pitch=.012+.009*breath, lean=.016*drift, yaw=.032*glance
    let nod=.026*breath, look=.128*glance+.046*sin(1.29*t+seed), roll=.019*drift
    let shift=.008*drift, rise=.005*breath, close=0
    const stroke=t*1.69+seed+.085*sin(t*.7+seed)
    const court=T.MathUtils.clamp((cue*58-13.28)*1.23,0,12.98)
    const offer=hold(court,1.25,3.55,7.45,10.8)
    const pause=hold(court,2.72,4.18,5.69,7.1),reach=hold(court,3.1,5.54,7.28,9.76)
    const cycle=(t+(scholar?0:6.4))%13
    const sip=hold(cycle,1.32,3.06,4.49,6.39)
    const tip=hold(cycle,3.06,3.78,4.02,4.49)
    const bowTime=(t+seed*1.5)%14
    const bow=hold(bowTime,2.1,4.78,6.64,10.27)
    if(keeper){
      lean-=angle*2.69;shift-=angle*.72;yaw-=angle*1.32
      pitch+=.064;look=-.39+.05*glance;nod=.133+angle*1.4
      rise+=angle*.21
    }else if(monk){
      const settle=hold(bowTime,.44,2.24,8.7,11.91)
      pitch+=.405*bow
      lean=.51*lean+.031*(1-settle)
      yaw=.46*yaw+.061*(1-settle)-.019*bow
      shift=.4*shift-.022+.018*settle
      nod+=.128+.172*hold(bowTime,1.72,4.1,7.42,10.83)
      look=.29*look+.139*(1-settle)
      roll+=.034*(1-bow);close=.74*bow
    }else if(boat){
      pitch=.064+.116*sin(stroke+.24);lean=.047*cos(stroke+.14)
      shift+=.024*cos(stroke);yaw=.138*sin(stroke-.44)
      nod-=.085*sin(stroke);look+=.23*hold((t+seed)%12,5,6.9,8,10)
      rise-=.022*(.5+.5*cos(2*stroke))
    }else if(seated){
      pitch+=.042+.065*sip-.08*tip;lean-=.019*sip
      look=look*(1-sip)+(scholar?-.07:.16)*sip
      nod=(1-sip)*(.055+.066*glance)+sip*(.046-.14*tip)
      roll*=1-sip;close=.46*tip
    }else if(role==='xu'){
      pitch+=.028+.105*offer;lean+=.032-.084*offer;yaw-=.022+.166*offer;shift-=.024*offer
      look=-.245+.31*offer+.024*glance
      nod+=.061-.102*offer+.164*hold(court,1.51,3.11,4.72,6.22);roll-=.055*offer
    }else if(role==='bai'){
      pitch+=.001+.064*pause;lean+=.049-.069*offer;yaw+=.072+.12*offer
      shift+=.017-.037*pause;roll+=.074*offer
      look=.369+.041*offer+.046*glance-.158*pause;nod+=.298*pause+.029*offer-.108
    }else{
      const scan=hold((t+seed)%15,2,4,7,11)
      look+=.36*scan;yaw+=.15*scan;nod+=.085*scan
    }
    if(!boat&&!keeper&&!seated){
      // Preserve the bow and aligned hands, but let weight and gaze settle
      // independently between actions instead of repeating a breathing sine.
      sampleMotion('idle',t+seed,captured)
      const f=monk?.43:.67
      pitch+=f*captured[3];lean-=f*captured[5];yaw+=f*captured[4]
      shift+=f*captured[0];rise+=f*captured[1]
      nod+=f*captured[6]*.47;look+=f*captured[7]*.65;roll-=f*captured[8]
    }
    hinge(body,pitch,lean,yaw,waist,shift,0,rise)
    hinge(head,nod,roll,look,neck).premultiply(body)
    hinge(skirt,.013*drift,.021*sin(t*1.62+seed),.013*glance,waist)
    const blinkTime=(t+seed)%10.7
    const blink=Math.max(close,hold(blinkTime,1,1.075,1.099,1.236),hold(blinkTime,5.82,5.913,5.95,6.12))
    lid.makeScale(1,1,1-.986*blink).setPosition(0,0,.986*eyeZ*blink).premultiply(head)
    if(boat){
      // Reverse feather at each end of the sweep, keeping the oarlock fixed.
      turn.makeRotationAxis(shaft,.36*cos(stroke))
      oar.makeRotationZ(.206*sin(stroke)).multiply(turn)
      oar.setPosition(temp.copy(pin).applyMatrix4(oar).negate().add(pin))
      left.copy(oar);right.copy(oar)
    }else if(keeper){
      hinge(left,0,angle,0,bellPivot);right.copy(left)
    }else if(monk){
      const lift=hold(bowTime,.42,2.94,8.2,11.7)
      hinge(left,-.149*lift,.044-.021*lift,-.056+.042*lift,prayer,.013-.012*lift,-.028*lift,.087*lift).premultiply(body)
      right.copy(left)
    }else if(role==='bai'){
      hinge(left,-.176*pause,-.108+.094*reach,-.055+.032*drift,lapel,-.014*reach,.018*pause,.04*pause+.006*breath).premultiply(body)
      hinge(right,.26-.403*reach,.057*glance,-.23+.165*reach,accept,-.029*reach,.049-.157*reach,-.061+.085*reach).premultiply(body)
    }else{
      if(!seated&&role!=='xu')hinge(left,-.061*glance,.023*breath,.05*drift,hangingL).premultiply(body)
      if(seated){
        const toast=hold(cycle,.24,1.32,1.58,2.89)
        hinge(left,-.087*toast,.04*toast,0,hangingL,-.022*toast,0,.011*breath).premultiply(body)
        // The upper rim, not the centre of the cup, meets the lower lip.
        // Once in contact it follows the skull even as the chin lifts.
        delta.copy(lip).applyMatrix4(hinge(turn,nod,roll,look,neck)).sub(edge).multiplyScalar(sip)
        hinge(right,-.035-.12*sip-.266*tip,.038*glance*(1-sip),.047*drift*(1-sip),edge,
          delta.x-.029*toast,delta.y-.057*toast,delta.z+.054*toast+.063*sin(PI*sip)).premultiply(body)
      }else if(role==='xu'){
        hinge(left,.09-.13*offer,-.072*offer,.04*glance,sash,-.017*offer,.014,.021*offer).premultiply(body)
        hinge(right,.13*offer+.019*breath,-.071*offer+.024*drift,.092*offer,parasol,
          -.047*offer,-.082*offer,.097*offer).premultiply(body)
      }else{
        const point=hold((t+seed)%15,2.47,4.09,6.41,8.23)
        hinge(right,-.68*point-.048*drift,-.065*point,.16*point,hangingR).premultiply(body)
      }
    }
    solveL();solveR()
    for(let i=1;i<joints.length;i++){
      if(i===9&&!boat)continue
      joints[i].premultiply(frame).multiply(inverse)
    }
  }
}

// Chain any prior stone, silk and portrait surface treatment. Never patch a
// shared scene material: every actor has its own palette but shares programs.
function skin(source,palette){
  const m=source.clone(), key=source.customProgramCacheKey()
  m.customProgramCacheKey=()=>`gesture:${key}`
  m.onBeforeCompile=(shader,renderer)=>{
    source.onBeforeCompile(shader,renderer)
    shader.uniforms.gesturePose=palette
    shader.vertexShader=`attribute float _gesture;
      uniform mat4 gesturePose[12];
      `+shader.vertexShader.replace(/void main\s*\(\s*\)\s*\{/,`void main() {
        float packedJoint = _gesture < 0.0 ? -1.0-_gesture : _gesture;
        int pairIndex = int(packedJoint)/256;
        float portion = mod(packedJoint,256.0)/255.0;
        mat4 pose = gesturePose[pairIndex/16];
        if(portion>0.0) pose = (1.0-portion)*pose + portion*gesturePose[pairIndex%16];`)
      .replace('#include <beginnormal_vertex>',`#include <beginnormal_vertex>
        objectNormal = mat3(pose)*objectNormal;
        #ifdef USE_TANGENT
          objectTangent = mat3(pose)*objectTangent;
        #endif`)
      .replace('#include <begin_vertex>',`#include <begin_vertex>
        transformed = (pose * vec4(transformed,1.0)).xyz;`)
  }
  return m
}

// These visitors were captured in different asymmetric poses. Interpolate
// their actual Blender skin matrices, with both phone grips on the same joint.
function visitor(group,clip,values,index){
  const matrices=Array.from({length:12},()=>new M())
  const palette={value:matrices}
  group.traverse(mesh=>{
    if(!mesh.isMesh||!mesh.geometry.hasAttribute('_gesture'))return
    mesh.material=skin(mesh.material,palette)
    if(mesh.castShadow)mesh.customDepthMaterial=skin(new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking}),palette)
    mesh.geometry.computeBoundingSphere()
    mesh.geometry.boundingSphere.radius+=.18
  })
  const stride=16*clip.joints.length,base=index*clip.frames*stride
  return t=>{
    const step=(t*clip.fps)%clip.frames,i=Math.floor(step),f=step-i
    let a=base+i*stride,b=base+((i+1)%clip.frames)*stride
    for(const joint of clip.joints){
      const e=matrices[joint].elements
      for(let k=0;k<16;k++)e[k]=values[a+k]+f*(values[b+k]-values[a+k])
      a+=16;b+=16
    }
  }
}

export function setup(model,id,clip,fields){
  const cast=[]
  let beam
  for(const group of model.children){
    if(group.name==='JingciStriker'){beam=group;continue}
    if(clip&&group.name.startsWith('Today_Scan')){
      cast.push(visitor(group,clip,fields.get(clip.file),clip.cast.indexOf(group.name)))
      continue
    }
    const role=group.name.startsWith('Boat_')?'boatman':/^Person_(monk|bai|xu|scholar|guest|boatman)_/.exec(group.name)?.[1]
    if(!role)continue
    let tag
    group.traverse(mesh=>{if(mesh.isMesh&&!tag)tag=mesh.geometry.getAttribute('_gesture')})
    if(tag)cast.push(actor(group,role,tag.getX(0)<0,id==='nanping'&&role==='monk'&&group.position.y>8))
  }
  return (time,cue)=>{
    const angle=beam?strike(time):0
    if(beam)beam.rotation.z=-angle
    for(const perform of cast)perform(time,angle,cue)
  }
}
