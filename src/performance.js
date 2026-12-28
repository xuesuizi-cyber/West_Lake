// Local-space deformation, shared by every material of a given actor. Array instances
// are kept intact: e.g. the petal rims and seedpod turn together around the same stem.
const bend={
  wing:`
    float travel=abs(position.z);
    float flap=sin(tick*42.+swayPhase)*.83+.12;
    float angle=sign(position.z)*flap*smoothstep(.034,.052,travel);
    vec2 pivot=vec2(.012,sign(position.z)*.028);
    transformed.yz=pivot+mat2(cos(angle),sin(angle),-sin(angle),cos(angle))*(position.yz-pivot);`,
  lotus:`
    float flex=smoothstep(0.,.8,position.y);
    transformed.xz+=vec2(.05,.017)*flex*(sin(swayPhase+tick*1.23)+.48*sin(tick*2.3+swayPhase));`,
  shoal:`
    float tail=1.-smoothstep(-.32,.04,position.x);
    transformed.z+=.068*sin(tick*5.1+swayPhase+position.x*6.)*tail;
    transformed.xz+=vec2(.36*sin(tick*.55+swayPhase),.22*cos(tick*.51+swayPhase));
    transformed.y+=.014*sin(tick*2.9+swayPhase);`,
  carp:`
    float tail=1.-smoothstep(-.295,.103,position.x);
    float beat=sin(tick*5.72+swayPhase+position.x*9.);
    transformed.z+=.081*beat*tail;
    transformed.x+=.017*tail*beat*beat;`,
  perch:headTurn(.043,.116,.098,.133,.57),
  duck:headTurn(.19,.226,.186,.277,.37),
  duckling:headTurn(.071,.092,.074,.113,.47),
  willow:`
    float flex=smoothstep(.55,2.1,position.y)*(1.-.71*smoothstep(2.,6.,position.y));
    transformed.xz+=vec2(.14,.07)*flex*(sin(swayPhase+tick*1.14)+.48*sin(tick*1.98+swayPhase*.59));`,
  leaves:`
    float phase=dot(surfacePos.xz,vec2(.42,.19))+tick*1.02;
    float wind=.037*sin(phase)+.026*sin(phase*1.5+position.y*.5)+.018*sin(phase*2.7);
    transformed.xz+=vec2(1.,.43)*wind*smoothstep(.04,.72,position.y);`,
}

function headTurn(x,y,low,high,amount){
  return `
    float neck=smoothstep(${low},${high},position.y);
    float swivel=${amount}*neck*(sin(tick*2.09+swayPhase)+.26*sin(tick*5.23));
    vec3 p=position-vec3(${x},${y},0.);
    p.xz=mat2(cos(swivel),sin(swivel),-sin(swivel),cos(swivel))*p.xz;
    float dip=neck*(.1*sin(tick*3.7+swayPhase)-.38*pow(max(0.,sin(tick*1.63+swayPhase)),6.));
    p.xy=mat2(cos(dip),sin(dip),-sin(dip),cos(dip))*p.xy;
    transformed=p+vec3(${x},${y},0.);`
}

export function surfaceDetails(root,clock){
  const variants=new Map()
  for(const group of root.children){
    const role=group.name
    let movement=''
    if(role.startsWith('BirdOriole'))movement='wing'
    else if(role.startsWith('Perch'))movement='perch'
    else if(role.startsWith('Duck'))movement=/^Duck[17]$/.test(role)?'duck':'duckling'
    else if(role.startsWith('huagangCarp'))movement='shoal'
    else if(/^Carp\d/.test(role))movement='carp'
    else if(role.startsWith('lotus'))movement='lotus'
    else if(role.startsWith('willow'))movement='willow'
    group.traverse(obj=>{
      if(!obj.isMesh)return
      const source=obj.material,name=source.name
      const green=/^(leaf|peach|willow|maple|lotus(?!Dew)|grass|reed|petal|crown)/.test(name)
      const stone=/^(stone|karst|plaster|tile|redWood|vermilion|wood$|darkWood|paleStone|wetStone|bronze|pathStone|darkStone|slate|lacquer|plumWood|patina|mistStone|templeOchre)/.test(name)
      const foliage=name.startsWith('crown')
      const petal=/^lotus-(pale|petal)$/.test(name)
      const pad=name==='lotus-pad',snow=name==='snow'
      const flotilla=role.startsWith('Boat_moon'),globe=name==='moonPaper'
      const lamp=flotilla&&!globe&&!/^Boat_moon00[0-2]$/.test(role)
      const skin=name.startsWith('portrait_')
      const fabric=/^(cloth|damask|ramie)/.test(name)
      const action=movement||(green&&obj.isInstancedMesh?'leaves':'')
      const local=skin||fabric||flotilla
      if(!action&&!stone&&!green&&!skin&&!fabric&&!flotilla&&!snow)return
      const key=source.uuid+action+lamp+flotilla
      if(variants.has(key)){obj.material=variants.get(key);return}
      const m=source.clone()
      obj.material=m
      variants.set(key,m)
      m.customProgramCacheKey=()=>`${action}:${stone}:${green}:${skin}:${fabric}:${foliage}:${lamp}:${flotilla}:${globe}:${petal}:${pad}:${snow}`
      m.onBeforeCompile=shader=>{
        shader.uniforms.tick=clock
        shader.vertexShader='uniform float tick;varying vec3 surfacePos;\n'+shader.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
          vec4 rest=vec4(position,1.);
          vec4 root=vec4(0.,0.,0.,1.);
          #ifdef USE_INSTANCING
            rest=instanceMatrix*rest;
            root=instanceMatrix*root;
          #endif
          surfacePos=${local?'position':'(modelMatrix*rest).xyz'};
          float swayPhase=dot((modelMatrix*root).xyz,vec3(.46,.071,.59))${action==='duckling'?'+4.43*dot(modelMatrix[3].xz,vec2(.78,.95))':''};
          ${bend[action]||''}`)
        shader.fragmentShader=`varying vec3 surfacePos;
          float grain(vec3 p){
            p=fract(p*.1031);p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);
          }
          float marble(vec3 p){
            vec3 a=floor(p),f=fract(p);f=f*f*(3.-2.*f);
            float x0=mix(grain(a),grain(a+vec3(1,0,0)),f.x);
            float x1=mix(grain(a+vec3(0,1,0)),grain(a+vec3(1,1,0)),f.x);
            float x2=mix(grain(a+vec3(0,0,1)),grain(a+vec3(1,0,1)),f.x);
            float x3=mix(grain(a+vec3(0,1,1)),grain(a+1.),f.x);
            return mix(mix(x0,x1,f.y),mix(x2,x3,f.y),f.z);
          }\n`+shader.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
          vec3 p=surfacePos;
          ${green?`float variation=marble(p*.68);
            diffuseColor.rgb*=.87+.31*variation+.09*sin(p.x+2.47*p.z);
            diffuseColor.rgb*=mix(.66,1.,smoothstep(0.,.34,p.y));`:''}
          ${stone?`float stain=marble(p*1.13), seep=marble(p*vec3(17.,.93,17.)+.27*stain);
            float runoff=smoothstep(.57,.9,seep+stain*.13);
            float tide=smoothstep(.035,.35,p.y+.056*stain+.034*seep);
            diffuseColor.rgb*=mix(vec3(.33,.44,.4),vec3(1.),tide)*(.84+.24*stain-.15*runoff);`:''}
          ${action==='carp'||action==='shoal'?`float caustics=marble(p*10.)*.22;
            diffuseColor.rgb=mix(diffuseColor.rgb*vec3(.72,.78,.71),vec3(.026,.096,.07),smoothstep(.025,.36,-p.y))+caustics*diffuseColor.rgb;`:''}
          ${skin?`float pores=marble(p*2300.);
            float nearSkin=1.-smoothstep(.00026,.00089,length(fwidth(p)));
            diffuseColor.rgb*=vec3(1.,.99,.987)*(1.+(pores-.5)*.084*nearSkin);`:''}
          ${snow?`float frost=marble(p*.89);
            float powder=(marble(p*18.4)-.5)*(1.-smoothstep(.021,.12,length(fwidth(p))));
            diffuseColor.rgb*=mix(vec3(.79,.855,.91),vec3(1.),frost)+.125*powder;`:''}
          ${fabric?`diffuseColor.rgb*=.96+.08*marble(p*14.);`:''}`)
        if(lamp)shader.fragmentShader=shader.fragmentShader.replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
          vec3 r=p-vec3(-1.13,1.47,.11);
          vec3 s=p-vec3(1.651,1.47,-.11);
          float spill=(1.15/(.36+dot(r,r))+.72/(.36+dot(s,s)))*(1.-smoothstep(1.56,1.87,p.y));
          totalEmissiveRadiance+=diffuseColor.rgb*vec3(.66,.303,.077)*spill;`)
        if(globe)shader.fragmentShader=shader.fragmentShader.replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
          float glow=.83+.23*smoothstep(.14,.89,abs(dot(normal,normalize(vViewPosition))));
          totalEmissiveRadiance*=glow*(p.x<0.?1.08:.84);`)
        // Thin tissues lit through the far face: preserve the veins on the
        // shadowed side rather than adding a uniform unlit pink component.
        if(pad||petal||skin)shader.fragmentShader=shader.fragmentShader.replace('#include <lights_fragment_end>',`#include <lights_fragment_end>
          #if NUM_DIR_LIGHTS > 0
            vec3 keyDirection=directionalLights[0].direction;
            vec3 viewRay=normalize(vViewPosition);
            float wrap=dot(normal,keyDirection);
            float scattering=pow(clamp(dot(-keyDirection,viewRay),0.,1.),3.);
            ${skin?`vec3 flesh=vec3(.045,.023,.015)*smoothstep(-.82,.18,wrap)*(1.-max(0.,wrap));
              reflectedLight.indirectDiffuse+=diffuseColor.rgb*flesh*directionalLights[0].color;
              reflectedLight.directSpecular*=.77;`:`
              float backLight=smoothstep(-.12,.76,-wrap);
              vec3 through=${pad?'vec3(.24,.31,.097)':'vec3(.39,.27,.21)'};
              reflectedLight.indirectDiffuse+=directionalLights[0].color*diffuseColor.rgb*through*(.083+backLight*(.65+.77*scattering));
              reflectedLight.directSpecular*=.53;`}
          #endif`)
        if(stone)shader.fragmentShader=shader.fragmentShader.replace('#include <roughnessmap_fragment>',`#include <roughnessmap_fragment>
          roughnessFactor=clamp(roughnessFactor*(.57+.51*tide)-.065*runoff,${flotilla?'.54':'.29'},1.);`)
        if(flotilla&&!globe)shader.fragmentShader=shader.fragmentShader.replace('#include <lights_fragment_end>',`#include <lights_fragment_end>
          reflectedLight.directSpecular*=vec3(.38,.285,.23);
          reflectedLight.indirectSpecular*=.53;`)
        // A spray is hundreds of leaves. A single microfacet lobe on its
        // carrier would produce bright diagonal flashes in the evening sun.
        if(foliage)shader.fragmentShader=shader.fragmentShader.replace('#include <lights_physical_fragment>',`#include <lights_physical_fragment>
          material.specularColor=vec3(.001);
          material.specularColorBlended=material.specularColor;
          material.specularF90=.004;`)
      }
    })
  }
}
