import * as T from 'three'
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js'

// Decode RGBE off the render thread. If module workers are unavailable, use
// exactly the same HDRLoader on the main thread, not an LDR substitute.
export async function decodeSky(blob,signal){
  const buffer=await blob.arrayBuffer()
  signal.throwIfAborted()
  if(typeof Worker==='undefined')return new HDRLoader().parse(buffer)
  let worker,abort
  try{
    worker=new Worker(new URL('./textureHDR.worker.js',import.meta.url),{type:'module'})
    return await new Promise((resolve,reject)=>{
      abort=()=>reject(signal.reason)
      signal.addEventListener('abort',abort,{once:true})
      worker.onmessage=event=>resolve(event.data)
      worker.onerror=event=>{event.preventDefault();reject(new Error(event.message))}
      worker.postMessage(buffer,[buffer])
    })
  }catch(error){
    if(signal.aborted)throw error
    const bytes=buffer.byteLength?buffer:await blob.arrayBuffer()
    signal.throwIfAborted()
    return new HDRLoader().parse(bytes)
  }finally{
    worker?.terminate()
    if(abort)signal.removeEventListener('abort',abort)
  }
}
export async function skyCapture(view,night,manager){
  const [sky,lunar] = await Promise.all([
    new HDRLoader(manager).loadAsync(__art__[view.sky]),
    night ? new T.TextureLoader(manager).loadAsync(__art__['lunar.jpg']) : null
  ])
  sky.mapping=T.EquirectangularReflectionMapping
  sky.wrapS=T.RepeatWrapping
  return {
    sky,lunar,
    replace({data,width,height,type}){
      // New identity invalidates Three's cached PMREM as well as GL storage.
      const next=new T.DataTexture(data,width,height,T.RGBAFormat,type)
      next.colorSpace=sky.colorSpace
      next.flipY=sky.flipY
      next.minFilter=sky.minFilter
      next.magFilter=sky.magFilter
      next.mapping=sky.mapping
      next.wrapS=sky.wrapS
      next.needsUpdate=true
      const previous=this.sky
      if(this.scene.environment===previous)this.scene.environment=next
      this.sky=this.photograph.value=next
      previous.dispose()
      previous.image.data=null
    },
    dispose(){this.sky.dispose();lunar?.dispose()}
  }
}

// Rotate the photographed sky so the main lobe and the physical key agree. The radius
// of both discs is deliberately enlarged to read in the same way as a long-lens insert.
export function skyDome(scene,colors,sun,night,clock,photo,view){
  const azimuth=Math.atan2(sun.z,sun.x)
  const heading=T.MathUtils.degToRad(view.heading)
  scene.environment=photo.sky
  scene.environmentRotation.y=heading-azimuth
  const dusk=view.sky==='xizhao.hdr'
  scene.environmentIntensity=dusk?.105:night?view.power*1.32:view.power*.72
  const material=new T.ShaderMaterial({
    side:T.BackSide,depthWrite:false,depthTest:false,
    uniforms:{sun:{value:sun},time:clock,evening:{value:0},photograph:{value:photo.sky},moonMap:{value:photo.lunar},
      zenith:{value:new T.Color(colors[0])},haze:{value:new T.Color(colors[1])},glow:{value:new T.Color(colors[2])},
      offset:{value:heading-azimuth},exposure:{value:view.power},night:{value:night?1:0}},
    vertexShader:`varying vec3 ray;
      void main(){ray=position;gl_Position=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.);}`,
    fragmentShader:`varying vec3 ray;
      uniform vec3 sun,zenith,haze,glow;
      uniform float time,night,offset,exposure,evening;
      uniform sampler2D photograph,moonMap;
      void main(){
        vec3 d=normalize(ray);
        float angle=length(d-sun);
        float y=max(0.,d.y);
        vec2 uv=vec2((atan(d.z,d.x)+offset)*.159155+.5+time*.00019,.5+asin(y)*.31831);
        vec3 raw=texture2D(photograph,uv).rgb;
        // Preserve the colour and cloud structure, suppress the original blown-out disc.
        float light=dot(raw,vec3(.2126,.7152,.0722));
        vec3 hdr=raw*min(1.,3.6/max(.0001,light))*exposure;
        float sunset=1.-smoothstep(.18,.57,glow.b);
        hdr*=mix(vec3(1.),vec3(1.15,.68,.49),sunset);
        float altitude=smoothstep(0.,.69,pow(y,.75));
        vec3 grad=mix(haze,zenith,altitude);
        vec3 col=mix(grad,hdr*(1.1-night*.58),smoothstep(.015,.34,y)*(.76-night*.24));
        col+=glow*mix(.24,.022,night)*exp(-angle*4.);
        col+=glow*mix(.92,.152,night)*exp(-angle*20.);
        ${dusk?`// A band of real clouds on the horizon lights from below.
        float arc=smoothstep(.064,.706,evening);
        float after=smoothstep(.738,.994,evening);
        float climb=smoothstep(.043,.48,y);
        vec3 horizon=mix(vec3(1.41,.883,.457),vec3(1.08,.288,.035),arc);
        vec3 high=mix(vec3(.753,.741,.756),vec3(.269,.198,.242),arc);
        vec3 cloud=raw*mix(vec3(1.,.884,.774),vec3(1.05,.675,.56),arc);
        col=mix(mix(horizon,high,climb),cloud,.21+.22*arc+.34*after);
        col*=1.-.18*arc-.22*after;
        col+=mix(vec3(.422,.275,.135),vec3(.88,.249,.012),arc)*exp(-angle*12.);
        col+=vec3(.94,.365,.052)*exp(-angle*50.);
        float r=.0103;`:`float r=mix(.014,.022,night);`}
        float halfPixel=max(.00016,min(fwidth(angle)*.64,.002));
        float disc=1.-smoothstep(r-halfPixel,r+halfPixel,angle);
        if(disc>0.){
          if(night>.5){
            vec3 xAxis=normalize(cross(sun,vec3(0,1,0)));
            vec3 yAxis=cross(xAxis,sun);
            vec2 lunarUV=.5+.493*vec2(dot(d,xAxis),dot(d,yAxis))/r;
            float mare=texture2D(moonMap,lunarUV).r;
            vec3 moon=vec3(1.14,1.055,.922)*(.43+3.73*mare*mare);
            col=mix(col,moon,disc);
          }else{col+=disc*mix(vec3(5.8,4.25,1.94),vec3(4.8,1.93,.41),smoothstep(.43,.88,evening));}
        }
        gl_FragColor=vec4(col,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  })
  photo.scene=scene
  photo.photograph=material.uniforms.photograph
  const mesh=new T.Mesh(new T.SphereGeometry(5600,64,48),material)
  mesh.frustumCulled=false
  mesh.renderOrder=-1
  return mesh
}
