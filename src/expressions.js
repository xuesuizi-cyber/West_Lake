import { MeshDepthMaterial, RGBADepthPacking, Vector3 } from 'three'

// Signed fields in one exactly representable integer. Work in the original
// head frame before the actor's joint palette, also in the sun's depth pass.
const deform=`
  attribute float _expression;
  uniform vec3 faceAxis, expression;
  vec3 facialOffset(vec3 p){
    int code=int(_expression);
    if(code==0)return vec3(0.);
    vec2 inward=vec2(-faceAxis.y,-faceAxis.x);
    if(code==512)return vec3(inward.x,0.,inward.y)*(.0026*expression.x);
    int close=code&1023, lift=(code>>10)&127, arch=code>>17;
    float sweep=float(close>=512?close-1024:close)*expression.x*.000025;
    float cheek=float(lift>=64?lift-128:lift)*expression.y*.00004;
    float brow=float(arch>=64?arch-128:arch)*expression.z*.000025;
    vec2 across=vec2(faceAxis.x,-faceAxis.y);
    vec2 pull=(.34*sign(dot(p.xz,across)+faceAxis.z)*across-.17*inward)*cheek;
    return vec3(pull.x,sweep+cheek+brow,pull.y);
  }
`

function bind(source, axis, weights) {
  const material=source.clone(), key=source.customProgramCacheKey()
  material.customProgramCacheKey=()=>`expression:${key}`
  material.onBeforeCompile=(shader,renderer)=>{
    source.onBeforeCompile(shader,renderer)
    shader.uniforms.faceAxis=axis
    shader.uniforms.expression=weights
    shader.vertexShader=deform+shader.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
      transformed+=facialOffset(position);`)
  }
  return material
}

// Binary search also supports seeking, reversed shots and crossing the loop.
function sample(track,t) {
  let lo=0, hi=track.length/2-1
  if(t<=track[0]||t>=track[hi*2])return 0
  while(hi-lo>1){
    const mid=(lo+hi)>>1
    if(track[2*mid]<=t)lo=mid
    else hi=mid
  }
  const i=lo*2
  return track[i+1]+(track[i+3]-track[i+1])*(t-track[i])/(track[i+2]-track[i])
}

export function expressions(model, clips) {
  const actors=[]
  for(const [name,{period,phase,axis,tracks}] of Object.entries(clips??{})){
    const frame={value:new Vector3(...axis)}, weights={value:new Vector3()}
    const variants=new Map()
    let depth
    model.getObjectByName(name).traverse(mesh=>{
      if(!mesh.isMesh||!mesh.geometry.getAttribute('_expression')?.array.some(x=>x!==0))return
      const source=mesh.material
      if(!variants.has(source))variants.set(source,bind(source,frame,weights))
      mesh.material=variants.get(source)
      if(mesh.castShadow){
        if(mesh.customDepthMaterial)mesh.customDepthMaterial=bind(mesh.customDepthMaterial,frame,weights)
        else mesh.customDepthMaterial=depth??=bind(new MeshDepthMaterial({depthPacking:RGBADepthPacking}),frame,weights)
      }
    })
    const prayer=name.startsWith('Person_monk_'), crossing=tracks.length===3
    const lift=tracks.at(-2), brow=tracks.at(-1), blink=crossing?tracks[0]:null
    const mark=name.startsWith('Song_') ? .435 : .625
    actors.push((elapsed,progress,roam)=>{
      const time=prayer?elapsed+phase:crossing&&roam!==undefined?mark*period+roam:progress*period
      const t=time%period
      weights.value.set(blink?sample(blink,t):0,sample(lift,t),sample(brow,t))
    })
  }
  let entered
  return (elapsed,progress,preset)=>{
    if(preset)entered??=elapsed
    else entered=undefined
    const roam=preset?elapsed-entered:undefined
    for(const update of actors)update(elapsed,progress,roam)
  }
}
