import { DataTexture, LinearFilter, LinearMipmapLinearFilter, Matrix4, RedFormat, Vector3, Vector4 } from 'three'

// Wide diffuse shadows outlive the moving orthographic shadow camera. Stamp
// each *actual* root and canopy footprint before frustum compaction. This
// also grounds small temple furniture between the corners of large flagstones.
function lightField(width,height,left,bottom,spanX,spanZ){
  const pixels=new Uint8Array(width*height).fill(255)
  const sx=width/spanX, sy=height/spanZ
  function penumbra(x,z,rx,rz,density){
    const u=(x-left)*sx-.5,v=(z-bottom)*sy-.5
    const w=rx*sx,h=rz*sy
    const x0=Math.max(0,Math.ceil(u-w)),x1=Math.min(width-1,Math.floor(u+w))
    const y0=Math.max(0,Math.ceil(v-h)),y1=Math.min(height-1,Math.floor(v+h))
    if(x0>x1||y0>y1)return
    for(let j=y0;j<=y1;j++){
      const a=1-((j-v)/h)**2
      for(let i=x0;i<=x1;i++){
        const f=a-((i-u)/w)**2
        if(f>0){
          const index=j*width+i
          pixels[index]=Math.round(pixels[index]*(1-density*f*f))
        }
      }
    }
  }
  const texture=new DataTexture(pixels,width,height,RedFormat)
  texture.magFilter=LinearFilter
  texture.minFilter=LinearMipmapLinearFilter
  texture.generateMipmaps=true
  texture.needsUpdate=true
  return {penumbra,texture,extent:new Vector4(left,bottom,1/spanX,1/spanZ)}
}

export function groundLight(model,id,sun,water){
  const temple=id==='nanping',snow=id==='snow'
  if(id!=='su'&&!temple&&!snow)return
  const {penumbra,texture,extent}=temple?lightField(2048,2048,-38,-42,68,68):
    snow?lightField(4096,3072,-226,-84,442,330):lightField(1024,4096,-394,-2730,540,2980)
  const p=new Vector3(),matrix=new Matrix4()
  model.updateMatrixWorld(true)
  for(const root of model.children){
    const mat=root.name.startsWith('JC_prayer_mat'),post=root.name.startsWith('JC_post_')
    if(!mat&&!post&&!/^(far)?(peach|willow|pine|maple)|^Jinsha(Camphor|Lakeside)|^SuDi(Plane|Camphor)|^Rime|^SnowLaurel/.test(root.name))continue
    // Multi-material primitives share the same instance array.
    const first=root.isInstancedMesh?root:root.children.find(o=>o.isInstancedMesh)
    if(!first)continue
    for(let i=0;i<first.count;i++){
      first.getMatrixAt(i,matrix)
      matrix.premultiply(first.matrixWorld)
      p.setFromMatrixPosition(matrix)
      const s=matrix.getMaxScaleOnAxis()
      if(mat||post){
        penumbra(p.x,p.z,.94*s,.86*s,.42)
        penumbra(p.x,p.z,.53*s,.53*s,.93)
      }else{
        const r=(snow?root.name.startsWith('SnowLaurel')?1.8:3.8:
          /^SuDi|^Jinsha/.test(root.name)?6.5:root.name.includes('peach')?3.55:4.78)*s
        penumbra(p.x,p.z,.57*r,.49*r,snow?.48:.57)
        penumbra(p.x-r*.35*sun.x,p.z-r*.35*sun.z,1.17*r,.95*r,snow?.27:.43)
        if(id==='su')penumbra(p.x-r*1.52,p.z+r*.28,r*1.71,r*.68,.28)
      }
    }
  }
  if(snow){
    penumbra(81.22548,120,.98,1.89,.65)
    for(const sign of [-1,1])penumbra(81.22548,120+sign*.73,.42,.27,.83)
  }
  if(temple){
    // Contacts of the central altar in the great hall and the lower tower.
    for(const [x,z,s] of [[-9,-21.279,1.482],[10,-.164,.863]]){
      penumbra(x,z,3.67*s,1.56*s,.67)
      for(const u of [-1,1])for(const v of [-1,1]){
        const a=x+u*s*2.155,b=z+v*s*.334
        penumbra(a,b,.56*s,.56*s,.61)
        penumbra(a,b,.225*s,.225*s,.91)
      }
    }
  }
  const bounds={value:extent},field={value:texture}
  const functionBody=`uniform sampler2D groundPenumbra;
    uniform vec4 penumbraBounds;
    float skyAccess(vec3 p){
      vec2 st=(p.xz-penumbraBounds.xy)*penumbraBounds.zw;
      float k=texture2D(groundPenumbra,clamp(st,0.,1.)).r;
      float h=${temple?'1.-smoothstep(3.11,3.79,p.y)':'1.-smoothstep(1.4,5.5,p.y)'};
      vec2 edge=min(st,1.-st);
      return mix(1.,k,h*${temple?'.90':'.71'}*smoothstep(0.,.009,min(edge.x,edge.y)));
    }\n`
  const world=model.getObjectByName('Landscape')
  world.traverse(mesh=>{
    if(!mesh.isMesh||!/^(snow$|#c6cbca|#acb4b4|grass|soil|silt|pathStone|stone|mistStone|paleStone|wetStone|darkStone|plaster|templeOchre|wood$|darkWood$)/.test(mesh.material.name))return
    const source=mesh.material, m=source.clone(), signature=source.customProgramCacheKey()
    mesh.material=m
    m.customProgramCacheKey=()=>`sky-access:${temple}:${signature}`
    m.onBeforeCompile=(shader,renderer)=>{
      source.onBeforeCompile(shader,renderer)
      shader.uniforms.groundPenumbra=field
      shader.uniforms.penumbraBounds=bounds
      shader.vertexShader='varying vec3 vGroundPoint;\n'+shader.vertexShader.replace('#include <project_vertex>',
        `#include <project_vertex>\n vGroundPoint=(modelMatrix*vec4(transformed,1.)).xyz;`)
      shader.fragmentShader=functionBody+'varying vec3 vGroundPoint;\n'+shader.fragmentShader.replace('#include <aomap_fragment>',
        `#include <aomap_fragment>
        float openSky=skyAccess(vGroundPoint);
        reflectedLight.indirectDiffuse*=openSky;
        reflectedLight.indirectSpecular*=openSky;
        reflectedLight.directDiffuse*=mix(.62,1.,openSky);`)
    }
  })
  if(!temple){
    const m=water.material
    m.uniforms.groundPenumbra=field;m.uniforms.penumbraBounds=bounds
    m.fragmentShader=functionBody+m.fragmentShader.replace('float vis=getShadowMask();',
      'float vis=getShadowMask();vis*=skyAccess(worldPosition.xyz);')
  }
  return texture
}
