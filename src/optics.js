import * as T from 'three'
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js'
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js'

// Both periods are exposed through the same lens. A feathered seam in linear
// light is deterministic even on a still frame; no vertex dithering or alpha sort.
export function optics(renderer,camera,id,handheld){
  const night=id==='moon'||id==='pools',size=new T.Vector2()
  const target=()=>new T.WebGLRenderTarget(1,1,{
    type:T.HalfFloatType,depthTexture:new T.DepthTexture(1,1,camera.reversedDepth?T.FloatType:T.UnsignedIntType),
    samples:Math.min(handheld?2:4,renderer.capabilities.maxSamples)
  })
  const frame=target()
  let other
  const bloom=new UnrealBloomPass(new T.Vector2(1,1),night?.077:id==='snow'?.031:id==='leifeng'?.026:.056,.43,night?1.02:1.44)
  const uniform={
    plate:{value:frame.texture},depth:{value:frame.depthTexture},dimensions:{value:size},
    principal:{value:new T.Vector2()},blur:{value:0},
    modern:{value:frame.texture},secondDepth:{value:frame.depthTexture},split:{value:-1},
    lensDepth:{value:new T.Vector2(camera.near,camera.far)},focus:{value:0},nearBlur:{value:false},proportion:{value:0},
    balance:{value:new T.Vector3(...({leifeng:[1.065,.96,.914],su:[.963,1.023,.99],willow:[.942,1.008,.97],pools:[1.095,1.034,1],snow:[1.047,1.066,1.09]}[id]||[1,1,1]))}
  }
  const lens=new T.ShaderMaterial({
    uniforms:uniform,depthTest:false,depthWrite:false,
    vertexShader:`varying vec2 st;
      void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`varying vec2 st;
      uniform vec2 lensDepth;
      uniform float focus,proportion,split,blur;
      uniform vec2 principal;
      uniform bool nearBlur;
      uniform vec3 balance;
      uniform vec2 dimensions;
      uniform sampler2D plate,depth,modern,secondDepth;
      float distanceAt(vec2 uv){
        float d=split>=uv.x?texture2D(secondDepth,uv).x:texture2D(depth,uv).x;
        #ifdef USE_REVERSED_DEPTH_BUFFER
          return lensDepth.x*lensDepth.y/mix(lensDepth.x,lensDepth.y,d);
        #else
          return exp2(d*log2(1.+lensDepth.y))-1.;
        #endif
      }
      float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711056,.00583715))));}
      vec3 sampleFilm(vec2 uv){
        vec3 col=texture2D(plate,uv).rgb;
        if(split>-.5)col=mix(col,texture2D(modern,uv).rgb,smoothstep(-.08,.08,split-uv.x));
        return col;
      }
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
        for(int i=0;i<8;i++){
          float a=.337+.78539816*float(i);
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
        return shadow*.125*(1.-smoothstep(38.,77.,dist));
      }
      void main(){
        vec2 pixel=1./dimensions;
        float dist=distanceAt(st),noise=hash(gl_FragCoord.xy);
        vec3 col=sampleFilm(st);
        if(dist<77.)col*=1.-vec3(.82,.91,.96)*obscurance(dist,pixel);
        // Macro and portrait lenses keep the whole foreground subject sharp.
        if(focus>0. && dist>focus+.16){
          float radius=clamp(blur*(1.-focus/dist),0.,blur)*dimensions.y/900.;
          vec3 sum=col;
          float total=1.;
          for(int i=0;i<24;i++){
            float a=float(i)*2.39996;
            vec2 q=st+vec2(cos(a),sin(a))*sqrt((float(i)+.5)/24.)*radius*pixel;
            float w=smoothstep(focus+.11,focus+.34,distanceAt(q));
            sum+=w*sampleFilm(q);total+=w;
          }
          col=mix(col,sum/total,smoothstep(focus+.16,focus+.47,dist));
        }
        // A long lens looking through a tree: branches soften as they come
        // up to the lens, but the distant architecture stays in focus.
        if(nearBlur && dist<9.){
          float radius=min(4.8,6.9/(dist+.45))*dimensions.y/900.;
          vec3 sum=col;
          for(int i=0;i<16;i++){
            float a=float(i)*2.39996;
            vec2 q=st+pixel*radius*sqrt((float(i)+.5)/16.)*vec2(cos(a),sin(a));
            sum+=texture2D(plate,q).rgb;
          }
          col=mix(col,sum/17.,1.-smoothstep(4.,9.,dist));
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
    bloom.render(renderer,null,out)
    renderer.setRenderTarget(null)
  }
  return {
    prewarm(scene){
      // Compile the two troupes against the same linear target as the film.
      // Neither the first gesture nor the wipe should build shaders on demand.
      const previous=renderer.getRenderTarget()
      renderer.setRenderTarget(frame)
      try{return renderer.compileAsync(scene,camera)}
      finally{renderer.setRenderTarget(previous)}
    },
    resize(world){
      renderer.getDrawingBufferSize(size)
      frame.setSize(size.x,size.y)
      other?.setSize(size.x,size.y)
      bloom.setSize(size.x,size.y)
      world.resize(size.x,size.y)
    },
    render(scene,world,distance,period,foreground,blur){
      const e=camera.projectionMatrix.elements
      uniform.principal.value.set(.5-.5*e[8],.5-.5*e[9])
      uniform.blur.value=blur
      uniform.focus.value=distance
      uniform.nearBlur.value=foreground
      uniform.proportion.value=size.y*.5/Math.tan(camera.fov*Math.PI/360)
      expose(scene,world,period===1,frame)
      if(period>0 && period<1){
        if(!other){
          other=target();other.setSize(size.x,size.y)
          uniform.modern.value=other.texture
          uniform.secondDepth.value=other.depthTexture
        }
        expose(scene,world,true,other)
        uniform.split.value=period*1.16-.08
      }else{
        uniform.split.value=-1
        if(handheld&&other){
          other.dispose();other=null
          uniform.modern.value=frame.texture
          uniform.secondDepth.value=frame.depthTexture
        }
      }
      quad.render(renderer)
    },
    dispose(){frame.dispose();other?.dispose();bloom.dispose();lens.dispose();quad.dispose()}
  }
}
