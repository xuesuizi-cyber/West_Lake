import * as T from 'three'
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js'
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js'

const vertexShader=`varying vec2 st;
  void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}`
const film=`
  varying vec2 st;
  uniform sampler2D plate,modern;
  uniform float split;
  uniform vec4 crop;
  vec2 songUV(vec2 p){return vec2(p.x*crop.x+crop.y,p.y);}
  vec2 todayUV(vec2 p){return vec2(p.x*crop.z+crop.w,p.y);}
  vec3 sampleFilm(vec2 uv){
    if(split<-.5)return texture2D(plate,uv).rgb;
    float blend=smoothstep(-.08,.08,split-uv.x);
    if(blend==0.)return texture2D(plate,songUV(uv)).rgb;
    if(blend==1.)return texture2D(modern,todayUV(uv)).rgb;
    return mix(texture2D(plate,songUV(uv)).rgb,texture2D(modern,todayUV(uv)).rgb,blend);
  }`

// The lighter path extracts highlights once from the combined exposure.
// Hardware mip filtering replaces ten separable passes and their targets.
function softBloom(uniform,threshold){
  const target=new T.WebGLRenderTarget(1,1,{
    type:T.HalfFloatType,depthBuffer:false,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter
  })
  const filter=new T.ShaderMaterial({
    uniforms:uniform,depthWrite:false,depthTest:false,vertexShader,
    fragmentShader:`${film}
      void main(){
        vec3 col=sampleFilm(st);
        float luma=dot(col,vec3(.2126,.7152,.0722));
        gl_FragColor=vec4(col*smoothstep(${threshold},${threshold+.01},luma),1.);
      }`
  })
  const pass=new FullScreenQuad(filter)
  uniform.glow.value=target.texture
  return {
    resize(w,h){
      target.setSize(Math.max(1,Math.round(w)),Math.max(1,Math.round(h)))
      return Math.ceil(target.width*target.height*8*4/3)
    },
    render(renderer){
      renderer.setRenderTarget(target)
      pass.render(renderer)
    },
    dispose(){target.dispose();filter.dispose();pass.dispose();uniform.glow.value=null}
  }
}

// Both periods are exposed through the same lens. A feathered seam in linear
// light is deterministic even on a still frame; no vertex dithering or alpha sort.
export function optics(renderer,camera,id,settings){
  const night=id==='moon'||id==='pools',size=new T.Vector2()
  const strength=night?.077:id==='snow'?.031:id==='leifeng'?.026:.056,threshold=night?1.02:1.44
  const stats={targetBytes:0,reflections:0,msaa:0,post:0,wipe:false}
  const target=()=>new T.WebGLRenderTarget(1,1,{
    type:settings.floatTargets?T.HalfFloatType:T.UnsignedByteType,
    depthTexture:new T.DepthTexture(1,1,camera.reversedDepth?T.FloatType:T.UnsignedIntType),
    samples:stats.msaa
  })
  const frame=target()
  let other,bloom,soft,bloomBytes=0
  const uniform={
    plate:{value:frame.texture},depth:{value:frame.depthTexture},dimensions:{value:size},
    principal:{value:new T.Vector2()},blur:{value:0},
    modern:{value:frame.texture},secondDepth:{value:frame.depthTexture},split:{value:-1},
    crop:{value:new T.Vector4(1,0,1,0)},glow:{value:null},quality:{value:0},
    lensDepth:{value:new T.Vector2(camera.near,camera.far)},focus:{value:0},nearBlur:{value:false},proportion:{value:0},
    balance:{value:new T.Vector3(...({leifeng:[1.065,.96,.914],su:[.963,1.023,.99],willow:[.942,1.008,.97],pools:[1.095,1.034,1],snow:[1.047,1.066,1.09]}[id]||[1,1,1]))}
  }
  const lens=new T.ShaderMaterial({
    uniforms:uniform,depthTest:false,depthWrite:false,
    vertexShader,
    fragmentShader:`${film}
      uniform vec2 lensDepth;
      uniform float focus,proportion,blur;
      uniform int quality;
      uniform vec2 principal;
      uniform bool nearBlur;
      uniform vec3 balance;
      uniform vec2 dimensions;
      uniform sampler2D depth,secondDepth,glow;
      float distanceAt(vec2 uv){
        float d=split>=uv.x?texture2D(secondDepth,todayUV(uv)).x:texture2D(depth,songUV(uv)).x;
        #ifdef USE_REVERSED_DEPTH_BUFFER
          return lensDepth.x*lensDepth.y/mix(lensDepth.x,lensDepth.y,d);
        #else
          return exp2(d*log2(1.+lensDepth.y))-1.;
        #endif
      }
      float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711056,.00583715))));}
      vec3 eyePoint(vec2 uv,float d){
        return vec3((uv-principal)*dimensions/proportion,-1.)*d;
      }
      vec3 neighbour(vec2 uv){
        return eyePoint(uv,distanceAt(uv));
      }
      // Use the neighbour from the same side of a depth discontinuity.
      // A silhouette must never project a dark fringe onto the sky.
      vec3 tangentAt(vec3 p,vec2 stepUV){
        vec3 a=neighbour(st+stepUV)-p,b=p-neighbour(st-stepUV);
        return abs(a.z)<abs(b.z)?a:b;
      }
      float obscurance(float dist,vec2 pixel){
        vec3 p=eyePoint(st,dist);
        vec3 u=tangentAt(p,vec2(pixel.x,0.)),v=tangentAt(p,vec2(0.,pixel.y));
        vec3 n=normalize(cross(u,v));
        float radius=clamp(.42*proportion/dist,3.,76.);
        float shadow=0.;
        // Fixed opposing azimuths, two radii. There is no screen noise or
        // history buffer to twinkle as the eye pans over paving or a sleeve.
        int count=quality==3?8:4;
        for(int i=0;i<count;i++){
          float a=.337+(quality==3?.78539816:1.57079632)*float(i);
          vec2 stepUV=pixel*vec2(cos(a),sin(a))*radius;
          float horizon=0.;
          for(int j=0;j<2;j++){
            vec3 ray=neighbour(st+stepUV*(j==0?.209:.812))-p;
            float r=length(ray);
            float obstruction=max(0.,dot(n,ray)-.0024)/max(r,.004);
            horizon=max(horizon,(1.-smoothstep(.105,.76,r))*max(0.,obstruction-.085));
          }
          shadow+=horizon;
        }
        return shadow/float(count)*(1.-smoothstep(38.,77.,dist));
      }
      void main(){
        vec2 pixel=1./dimensions;
        float dist=quality>0?distanceAt(st):0.,noise=hash(gl_FragCoord.xy);
        vec3 col=sampleFilm(st);
        if(quality>=2 && dist<77.)col*=1.-vec3(.82,.91,.96)*obscurance(dist,pixel);
        // Macro and portrait lenses keep the whole foreground subject sharp.
        if(focus>0. && dist>focus+.16){
          float radius=clamp(blur*(1.-focus/dist),0.,blur)*dimensions.y/900.;
          vec3 sum=col;
          float total=1.;
          int count=quality==3?24:(quality==2?12:6);
          for(int i=0;i<count;i++){
            float a=float(i)*2.39996;
            vec2 q=st+vec2(cos(a),sin(a))*sqrt((float(i)+.5)/float(count))*radius*pixel;
            float w=smoothstep(focus+.11,focus+.34,distanceAt(q));
            sum+=w*sampleFilm(q);total+=w;
          }
          col=mix(col,sum/total,smoothstep(focus+.16,focus+.47,dist));
        }
        // A long lens looking through a tree: branches soften as they come
        // up to the lens, but the distant architecture stays in focus.
        if(quality>0 && nearBlur && dist<9.){
          float radius=min(4.8,6.9/(dist+.45))*dimensions.y/900.;
          vec3 sum=col;
          int count=quality==3?16:(quality==2?8:4);
          for(int i=0;i<count;i++){
            float a=float(i)*2.39996;
            vec2 q=st+pixel*radius*sqrt((float(i)+.5)/float(count))*vec2(cos(a),sin(a));
            sum+=texture2D(plate,songUV(q)).rgb;
          }
          col=mix(col,sum/float(count+1),1.-smoothstep(4.,9.,dist));
        }
        if(quality==1 || quality==2){
          col+=${strength}*(textureLod(glow,st,1.5).rgb+textureLod(glow,st,3.5).rgb+
            textureLod(glow,st,5.5).rgb);
        }
        vec2 r=st-.5;
        col*=balance*(1.-.29*dot(r,r));
        gl_FragColor=vec4(col,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        gl_FragColor.rgb+=(noise-.5)*.006;
      }`
  })
  const quad=new FullScreenQuad(lens)
  function expose(scene,world,modern,out){
    world.prepare(renderer,camera,modern)
    renderer.setRenderTarget(out)
    renderer.render(scene,camera)
    bloom?.render(renderer,null,out)
  }
  function releaseOther(){
    if(!other)return
    other.dispose()
    other=null
    frame.scissorTest=false
    uniform.crop.value.set(1,0,1,0)
    uniform.plate.value=uniform.modern.value=frame.texture
    uniform.depth.value=uniform.secondDepth.value=frame.depthTexture
    uniform.split.value=-1
  }
  function releaseBloom(){
    if(bloom){
      bloom.materialHighPassFilter.dispose()
      bloom.dispose()
      bloom=null
    }
    soft?.dispose()
    soft=null
    bloomBytes=0
  }
  function updateBytes(world){
    const pixels=(frame.width+(other?.width||0))*frame.height
    stats.targetBytes=world.targetBytes+bloomBytes+pixels*(settings.floatTargets?12:8)*(1+stats.msaa)
    stats.wipe=!!other
  }
  return {
    stats,
    async prewarm(scene,signal){
      // Three's compileAsync keeps polling disposed programs after device loss.
      // Stop checking as soon as the scene is cancelled.
      const previous=renderer.getRenderTarget()
      renderer.setRenderTarget(frame)
      let materials
      try{materials=renderer.compile(scene,camera)}
      finally{renderer.setRenderTarget(previous)}
      if(!renderer.extensions.has('KHR_parallel_shader_compile'))return
      const deadline=performance.now()+30000
      while(materials.size){
        signal.throwIfAborted()
        if(renderer.getContext().isContextLost()||performance.now()>deadline)
          throw Object.assign(new Error('Shader preparation interrupted'),{code:'RENDER'})
        for(const material of materials){
          if(renderer.properties.get(material).currentProgram.isReady())materials.delete(material)
        }
        if(materials.size)await new Promise(resolve=>setTimeout(resolve,16))
      }
    },
    resize(world){
      renderer.getDrawingBufferSize(size)
      releaseOther()
      stats.msaa=settings.floatTargets?Math.min(settings.msaa,renderer.capabilities.maxSamples):0
      if(frame.samples!==stats.msaa){
        frame.dispose()
        frame.samples=stats.msaa
      }
      frame.setSize(size.x,size.y)
      const quality=settings.floatTargets?settings.post:0
      if(quality===0||(quality===3)!==(stats.post===3))releaseBloom()
      stats.post=uniform.quality.value=quality
      if(quality===3){
        bloom??=new UnrealBloomPass(size,strength,.43,threshold)
        bloom.setSize(size.x,size.y)
        bloomBytes=0
        for(const t of [bloom.renderTargetBright,...bloom.renderTargetsHorizontal,...bloom.renderTargetsVertical]){
          t.depthBuffer=false
          bloomBytes+=t.width*t.height*8
        }
      }else if(quality){
        soft??=softBloom(uniform,threshold)
        const scale=quality===2?.5:.25
        bloomBytes=soft.resize(size.x*scale,size.y*scale)
      }
      world.resize(size.x,size.y)
      updateBytes(world)
    },
    render(scene,world,distance,period,foreground,blur){
      const e=camera.projectionMatrix.elements
      uniform.principal.value.set(.5-.5*e[8],.5-.5*e[9])
      uniform.blur.value=blur
      uniform.focus.value=distance
      uniform.nearBlur.value=foreground
      uniform.proportion.value=size.y*.5/Math.tan(camera.fov*Math.PI/360)
      const wipe=period>0&&period<1
      let song=frame,today
      if(wipe){
        const split=period*1.16-.08
        const w=size.x,h=size.y
        // Each era needs its own cast, shadows and reflection. On lighter
        // tiers crop only the smaller plate; keep the full viewport so
        // silhouettes, depth derivatives and projected pixel sizes agree.
        // Full bloom needs both complete source images, including off-seam light.
        if(!other){
          other=target()
          other.setSize(bloom?w:Math.min(w,Math.ceil(w*.58)+2),h)
          updateBytes(world)
        }
        const right=!bloom&&period>.5
        song=right?other:frame
        today=right?frame:other
        if(!bloom){
          const start=Math.max(0,Math.floor(w*(split-.08))-1)
          const end=Math.min(w,Math.ceil(w*(split+.08))+1)
          const offset=right?w-other.width:0
          other.viewport.set(-offset,0,w,h)
          song.scissor.set(start-offset,0,w-start,h)
          today.scissor.set(0,0,end,h)
          frame.scissorTest=other.scissorTest=true
          uniform.crop.value.set(w/song.width,-offset/song.width,w/today.width,0)
        }
        uniform.split.value=split
        uniform.plate.value=song.texture
        uniform.depth.value=song.depthTexture
        uniform.modern.value=today.texture
        uniform.secondDepth.value=today.depthTexture
      }else if(other){releaseOther();updateBytes(world)}
      // Advance transforms once per presentation, not once per camera and
      // troupe. Only water moves between passes and updates itself explicitly.
      const auto=scene.matrixWorldAutoUpdate
      if(auto){
        scene.updateMatrixWorld()
        scene.matrixWorldAutoUpdate=false
      }
      try{
        expose(scene,world,period===1,song)
        if(wipe)expose(scene,world,true,today)
      }finally{
        scene.matrixWorldAutoUpdate=auto
      }
      stats.reflections=world.reflections
      soft?.render(renderer)
      renderer.setRenderTarget(null)
      quad.render(renderer)
    },
    dispose(){frame.dispose();releaseOther();releaseBloom();lens.dispose();quad.dispose()}
  }
}
