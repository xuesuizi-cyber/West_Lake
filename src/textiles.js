import { DataTexture, FloatType, MeshDepthMaterial, RGBADepthPacking, RGBAFormat } from 'three'

// Bind the solved, metre-scale cloth displacements before skinning, including
// in the shadow pass. Nearest fetches also work without float linear filtering.
const loom=`
  attribute float _warp, _weft;
  uniform highp sampler2D drape;
  uniform float clothTime;
  uniform ivec3 pattern;
  vec3 course(ivec2 cell, vec2 uv, int frame, out vec3 across, out vec3 along){
    cell.y=(cell.y+pattern.x*frame)%(pattern.x*pattern.y);
    vec3 a=texelFetch(drape,cell,0).xyz;
    vec3 b=texelFetch(drape,cell+ivec2(1,0),0).xyz;
    vec3 c=texelFetch(drape,cell+ivec2(0,1),0).xyz;
    vec3 d=texelFetch(drape,cell+ivec2(1,1),0).xyz;
    across=mix(b-a,d-c,uv.y);
    along=mix(c-a,d-b,uv.x);
    return mix(mix(a,b,uv.x),mix(c,d,uv.x),uv.y);
  }
  vec3 fabricOffset, weaveX, weaveY;
  void drapeCloth(){
    fabricOffset=vec3(0.);
    if(_weft<0.)return;
    vec2 coords=vec2(_weft,_warp);
    float tick=mod(clothTime*float(pattern.z),float(pattern.y));
    vec3 ux,vx,uy,vy;
    vec3 a=course(ivec2(coords),fract(coords),int(tick),ux,uy);
    vec3 b=course(ivec2(coords),fract(coords),int(tick)+1,vx,vy);
    fabricOffset=mix(a,b,fract(tick));
    weaveX=mix(ux,vx,fract(tick));
    weaveY=mix(uy,vy,fract(tick));
  }
`

function bind(source, atlas, pattern, time) {
  const material=source.clone(), key=source.customProgramCacheKey()
  material.customProgramCacheKey=()=>`loom:${key}`
  material.onBeforeCompile=(shader,renderer)=>{
    source.onBeforeCompile(shader,renderer)
    shader.uniforms.drape=atlas
    shader.uniforms.pattern=pattern
    shader.uniforms.clothTime=time
    shader.vertexShader=loom+shader.vertexShader
      .replace(/void main\s*\(\s*\)\s*\{/,`void main(){ drapeCloth();`)
      .replace('#include <begin_vertex>',`#include <begin_vertex>
        transformed+=fabricOffset;`)
      .replace('#include <beginnormal_vertex>',`#include <beginnormal_vertex>
        if(_weft>=0.){
          // First-order inverse transpose for the displaced pleats. The
          // angular coordinate is atan(.8*x,z); the other axis is height.
          float angular=0.127323954*float(textureSize(drape,0).x-1)/max(.012,dot(position.xz*vec2(.64,1.),position.xz));
          vec3 grad=vec3(position.z,0.,-position.x)*angular;
          objectNormal=normalize(objectNormal-dot(objectNormal,weaveX)*grad-
            dot(objectNormal,weaveY)*vec3(0.,float(pattern.x-1),0.));
        }`)
  }
  return material
}

export function dress(model, cloth, fields, clock){
  const textures=[]
  for(const {rows,columns,count,fps,actors,file} of Object.values(cloth)){
    const data=fields.get(file), pixels=new Float32Array(4*rows*columns*count)
    for(let i=0,j=0;i<data.length;i+=3,j+=4){
      pixels[j]=data[i];pixels[j+1]=data[i+2];pixels[j+2]=-data[i+1]
    }
    const texture=new DataTexture(pixels,columns,count*rows,RGBAFormat,FloatType)
    texture.needsUpdate=true
    textures.push(texture)
    const atlas={value:texture},pattern={value:new Int32Array([rows,count,fps])}
    const bindings=new Map()
    const depth=bind(new MeshDepthMaterial({depthPacking:RGBADepthPacking}),atlas,pattern,clock)
    for(const name of actors)model.getObjectByName(name).traverse(obj=>{
      if(!obj.isMesh||!obj.geometry.getAttribute('_weft')?.array.some(x=>x>=0))return
      const source=obj.material
      if(!bindings.has(source))bindings.set(source,bind(source,atlas,pattern,clock))
      obj.material=bindings.get(source)
      if(obj.castShadow)obj.customDepthMaterial=obj.customDepthMaterial?bind(obj.customDepthMaterial,atlas,pattern,clock):depth
    })
  }
  return ()=>{for(const texture of textures)texture.dispose()}
}
