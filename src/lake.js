import * as T from 'three'

export const mirrorScale=.957

// Highest screen-space row that can meet the lake. Include both corners
// when the camera rolls and retain off-centre photographic projections.
export function waterHorizon(camera){
  const m=camera.matrixWorld.elements,e=camera.projectionMatrix.elements
  if(m[5]<=0)return Infinity
  return (m[9]+(Math.abs(m[1])-m[1]*e[8])/e[0])*e[5]/m[5]-e[9]
}

// Wave heights are optical slopes. No moving triangles cross a leaf or the
// inside of a boat. The lake and every floor share the same depth attachment.
function surfaceShader(id,emitters,pond){
  const rain=id==='su'||id==='willow',winter=id==='snow',dusk=id==='leifeng'
  return `
    uniform sampler2D mirrorSampler,normalSampler;
    uniform float time,distortionScale;
    uniform vec3 sunColor,sunDirection,eye,waterColor;
    ${pond?'uniform vec2 shallows;':''}
    ${emitters?`uniform vec4 hulls[${emitters}];
    uniform int activeKeels;`:''}
    varying vec4 mirrorCoord,worldPosition;
    #include <common>
    #include <packing>
    #include <bsdfs>
    #include <fog_pars_fragment>
    #include <logdepthbuf_pars_fragment>
    #include <lights_pars_begin>
    #include <shadowmap_pars_fragment>
    #include <shadowmask_pars_fragment>

    vec2 wave(vec2 uv){
      // A long-lens grazing footprint can span several metres in depth but
      // only centimetres laterally. Retain the cross-wind spatial variation.
      vec2 a=dFdx(uv), b=dFdy(uv);
      float width=max(length(a),length(b));
      float k=.044/max(.044,width);
      vec2 slope=textureGrad(normalSampler,uv,k*a,k*b).rg-.5;
      return slope*(1.-smoothstep(.064,.64,width));
    }
    ${rain?`
    vec2 drops(vec2 p){
      vec2 cell=floor(p);
      vec3 seed=fract(vec3(cell.xyx)*vec3(.11369,.13787,.12937));
      seed+=dot(seed,seed.yzx+19.19);
      seed=fract((seed.xxy+seed.yzz)*seed.zyx);
      vec2 offset=fract(p)-.5-.35*(seed.xy-.5);
      float age=fract(time*1.36+seed.z),r=length(offset);
      float wave=(r-.31*age)*96.;
      float strength=sin(wave)*exp(-.013*wave*wave)*sin(3.14159*age);
      return offset/max(r,.003)*strength;
    }`:''}
    void main(){
      #include <logdepthbuf_fragment>
      vec3 toEye=eye-worldPosition.xyz;
      float range=length(toEye);
      vec3 v=toEye/range;
      vec2 p=worldPosition.xz;
      float footprint=length(fwidth(p));
      mat2 crossWind=mat2(.8139,.581,-.581,.8139);
      mat2 swell=mat2(.9523,-.3052,.3052,.9523);
      vec2 slope=wave(p/7.8+vec2(.012,.034)*time);
      slope+=.86*(wave(crossWind*p/14.4-vec2(.014,.025)*time)*crossWind);
      slope+=.84*(wave(swell*p/32.7+vec2(-.005,.011)*time)*swell);
      slope+=.63*(wave(crossWind*p/77.3+vec2(.002,.006)*time)*crossWind);
      slope*=${dusk?'.234':winter?'.083':rain?'.11':'.139'};
      ${id==='su'||winter?`// Wind lanes several metres across survive even the
      // grazing footprint of the 337 m reverse angle across Yue Lake.
      vec2 windward=wave(swell*p/vec2(437.,183.)+time*vec2(.0004,.00095));
      vec2 leeward=wave(crossWind*p/vec2(246.,374.)-time*vec2(.00086,.00035));
      float reach=smoothstep(12.,75.,range);
      slope+=reach*(windward+.61*leeward)*${winter?'.079':'.142'};`:''}
      ${rain?`float fadeRain=1.-smoothstep(.005,.046,footprint);
      slope+=.081*fadeRain*(drops(p*1.27)+.68*drops(p.yx*1.78+2.01).yx);`:''}
      float wake=0.;
      ${emitters?`// Each emitting keel carries its own rotated, expanding wave train.
      for(int i=0;i<${emitters};i++){
        if(i>=activeKeels)break;
        vec2 delta=p-hulls[i].xy,axis=hulls[i].zw;
        float sizeSq=dot(axis,axis);
        if(dot(delta,delta)>156.*sizeSq)continue;
        vec2 local=vec2(dot(delta,axis),dot(delta,vec2(-axis.y,axis.x)))/sizeSq;
        float trail=1.85-local.x;
        float edge=abs(local.y)-.82-.34*trail;
        float w=smoothstep(-.4,1.,trail)*(1.-smoothstep(2.,11.,trail));
        float filterWidth=footprint*inversesqrt(sizeSq);
        float ripple=length(local*vec2(.55,1.));
        float ring=sin(ripple*9.8-time*4.8)*exp(-1.54*abs(ripple-1.15));
        float crest=cos(edge*8.5-time*3.1)*exp(-.91*edge*edge);
        float fringe=exp(-3.2*edge*edge)*w;
        float detail=1.-smoothstep(.088,.54,filterWidth);
        float folds=(.98*crest*w+.64*ring)*detail;
        slope+=.101*inversesqrt(sizeSq)*vec2(-axis.y,axis.x)*sign(local.y)*folds;
        wake+=max(0.,folds)*.64+fringe*.27*(1.-smoothstep(.31,2.4,filterWidth));
      }`:''}
      vec3 n=normalize(vec3(slope.x,1.,slope.y));
      float theta=clamp(dot(v,n),0.,1.);
      float fresnel=mix(${winter?'.32':rain?'.24':'.175'},1.,pow(1.-theta,5.));
      vec2 uv=mirrorCoord.xy/mirrorCoord.w;
      vec2 distort=slope*vec2(.66,1.)*distortionScale*(.027+.134/max(1.9,range));
      ${id==='su'||winter?`distort.y+=reach*(${winter?'.032':'.058'}*windward.y+.021*leeward.x);`:''}
      vec2 border=min(uv,1.-uv);
      vec2 sampleUV=uv+distort*smoothstep(0.,.035,min(border.x,border.y));
      vec2 spread=vec2(0.,.00038+.00084*smoothstep(3.,34.,range));
      vec3 refl=texture2D(mirrorSampler,sampleUV).rgb*.58+
        .21*(texture2D(mirrorSampler,sampleUV+spread).rgb+texture2D(mirrorSampler,sampleUV-spread).rgb);
      float vis=getShadowMask();
      float incidence=max(0.,dot(reflect(-sunDirection,n),v));
      vec3 body=(.49+.34*theta)*waterColor*(.71+.29*vis);
      ${id==='su'?`// Broad shears and gusts still resolve from above the lake
      // after tiny capillary ripples fall below the pixel footprint.
      vec2 advection=time*vec2(.00071,-.00025);
      float gust=texture2D(normalSampler,crossWind*p/vec2(1440.,578.)+advection).g-.5;
      float fetch=texture2D(normalSampler,p/4220.-advection*.7).g-.5;
      float high=smoothstep(11.,105.,eye.y);
      float veil=smoothstep(-.41,.39,.79*fetch+.48*gust+.32*windward.y);
      float chop=.39*windward.y+.37*leeward.x+.36*slope.y;
      float glint=smoothstep(.105,.33,chop)*(.32+.68*veil);
      body*=mix(vec3(1.),mix(vec3(.61,.79,.76),vec3(.99,1.22,1.15),veil),high);
      fresnel=mix(fresnel,clamp(.081+.095*veil+.18*chop+.14*glint,.02,.39),high);
      refl*=mix(vec3(1.),vec3(.72,.90,1.06),high);`:''}
      vec3 color=mix(body,refl,fresnel);
      color+=vec3(.64,.83,.86)*wake*min(.29,.026+dot(refl+body,vec3(.27,.61,.12))*.42);
      ${dusk?`float sunlit=pow(max(0.,dot(normalize(toEye.xz),-normalize(sunDirection.xz))),118.);
      float flecks=pow(incidence,1560.);
      float ridge=pow(max(0.,dot(n,normalize(sunDirection+v))),1050.);
      color+=vec3(1.,.308,.041)*vis*sunlit*(2.86*flecks+1.48*ridge+.049);`:
      `color+=sunColor*vis*pow(incidence,740.)*fresnel*${winter?'.13':'1.61'};`}
      float opacity=1.;
      ${pond?'opacity=mix(.21+.61*fresnel,1.,smoothstep(3.2,6.2,length(shallows-p)));':''}
      gl_FragColor=vec4(color,opacity);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      #include <fog_fragment>
    }`
}

export function lake(id,colors,sun,ripples,pond,model,settings){
  const rain=id==='su'||id==='willow',winter=id==='snow',dusk=id==='leifeng'
  ripples.wrapS=ripples.wrapT=T.RepeatWrapping
  ripples.anisotropy=8
  const grid=new T.PlaneGeometry(2,2,128,128),points=grid.attributes.position
  const distance=t=>Math.sign(t)*(22*Math.abs(t)+8000*Math.abs(t)**3.2)
  for(let i=0;i<points.count;i++)points.setXY(i,distance(points.getX(i)),distance(points.getY(i)))
  grid.computeBoundingSphere()
  const reflection=new T.WebGLRenderTarget(1,1,{
    type:settings.floatTargets?T.HalfFloatType:T.UnsignedByteType,
    depthTexture:new T.DepthTexture(1,1,T.FloatType)
  })
  const textureMatrix=new T.Matrix4()
  const uniform={
    ...T.UniformsUtils.merge([T.UniformsLib.fog,T.UniformsLib.lights]),
    normalSampler:{value:ripples},mirrorSampler:{value:reflection.texture},
    textureMatrix:{value:textureMatrix},eye:{value:new T.Vector3()},time:{value:0},
    sunDirection:{value:sun},sunColor:{value:new T.Color(colors[3])},
    waterColor:{value:new T.Color(colors[5])},
    distortionScale:{value:winter?1.29:rain?1.66:dusk?2.69:1.64}
  }
  const trails=model.children.filter(o=>/^(Boat_|Duck)/.test(o.name)).map(o=>({
    obj:o,width:/^Boat_(SuPainted|Barge)/.test(o.name)?1.22:o.name.startsWith('Boat_')?.86:/^Duck[17]$/.test(o.name)?.144:.059
  }))
  const hulls=trails.map(()=>new T.Vector4())
  const domain=new T.Frustum(),wakeBounds=new T.Sphere()
  if(trails.length){
    uniform.hulls={value:hulls}
    uniform.activeKeels={value:0}
  }
  if(pond){
    const [x,y]=id==='willow'?[-4,18]:pond[2][1]
    uniform.shallows={value:new T.Vector2(x,-y)}
  }
  const material=new T.ShaderMaterial({
    uniforms:uniform,lights:true,fog:true,transparent:!!pond,
    vertexShader:`
      uniform mat4 textureMatrix;
      varying vec4 mirrorCoord,worldPosition;
      #include <common>
      #include <fog_pars_vertex>
      #include <shadowmap_pars_vertex>
      #include <logdepthbuf_pars_vertex>
      void main(){
        worldPosition=modelMatrix*vec4(position,1.);
        mirrorCoord=textureMatrix*worldPosition;
        vec4 mvPosition=modelViewMatrix*vec4(position,1.);
        gl_Position=projectionMatrix*mvPosition;
        #include <beginnormal_vertex>
        #include <defaultnormal_vertex>
        #include <logdepthbuf_vertex>
        #include <fog_vertex>
        #include <shadowmap_vertex>
      }`,
    fragmentShader:surfaceShader(id,trails.length,pond)
  })
  const water=new T.Mesh(grid,material)
  water.rotation.x=-Math.PI/2
  water.receiveShadow=true
  // Finish the reflection before opening the multisampled main framebuffer.
  // Nested framebuffer switches during a draw lose depth on some tile GPUs.
  const mirror=new T.PerspectiveCamera(),direction=new T.Vector3()
  const plane=new T.Plane(),clip=new T.Vector4(),corner=new T.Vector4()
  const view=new T.Matrix4(),projection=new T.Matrix4(),wakeProjection=new T.Matrix4()
  let reflectedAt=-Infinity,reflectedEra,reflections=0
  water.frustumCulled=false
  return {
    surface:water,
    get reflections(){return reflections},
    get targetBytes(){return reflection.width*reflection.height*(settings.floatTargets?12:8)},
    prepare(renderer,scene,camera,time,filming,modern){
      // Every directed Jingci view faces inland, behind the compound wall.
      // Free flight retains the entire lake, including from the upper storey.
      uniform.time.value=time*(winter?.32:1)
      camera.updateMatrixWorld()
      const horizon=waterHorizon(camera)
      water.visible=horizon>-1&&!(id==='nanping'&&filming)
      if(!water.visible){
        reflectedAt=-Infinity
        return
      }
      if(trails.length){
        let count=0
        domain.setFromProjectionMatrix(wakeProjection.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse),
          camera.coordinateSystem,camera.reversedDepth)
        for(const {obj,width} of trails){
          wakeBounds.set(obj.position,13*width)
          if(!domain.intersectsSphere(wakeBounds))continue
          direction.set(1,0,0).applyQuaternion(obj.quaternion)
          hulls[count++].set(obj.position.x,obj.position.z,direction.x*width,direction.z*width)
        }
        uniform.activeKeels.value=count
      }
      water.position.set(camera.position.x,0,camera.position.z)
      water.updateMatrixWorld()
      uniform.eye.value.copy(camera.position)
      // Never reuse a different viewpoint or troupe, even for one frame
      // after a cut. Waves and hulls above run at the presentation rate.
      if(settings.tier<3&&!settings.moving&&settings.reflectionHz>0&&
        time>=reflectedAt&&time-reflectedAt+1e-5<1/settings.reflectionHz&&modern===reflectedEra&&
        view.equals(camera.matrixWorld)&&projection.equals(camera.projectionMatrix))return
      water.visible=false
      view.copy(camera.matrixWorld)
      projection.copy(camera.projectionMatrix)
      reflectedAt=time
      reflectedEra=modern
      reflections++
      mirror.position.copy(camera.position)
      mirror.position.y*=-1
      mirror.up.setFromMatrixColumn(view,1)
      mirror.up.y*=-1
      direction.setFromMatrixColumn(view,2).negate()
      direction.y*=-1
      mirror.lookAt(direction.add(mirror.position))
      mirror.updateMatrixWorld()
      mirror._reversedDepth=camera.reversedDepth
      mirror.near=camera.near
      mirror.far=camera.far
      // Reflection reverses the camera's horizontal axis, including the
      // one-yuan framing offset. Overscan leaves pixels for wave distortion.
      mirror.projectionMatrix.copy(camera.projectionMatrix)
      const e=mirror.projectionMatrix.elements
      e[0]*=mirrorScale;e[5]*=mirrorScale;e[8]*=-mirrorScale;e[9]*=mirrorScale
      textureMatrix.set(.5,0,0,.5,0,.5,0,.5,0,0,.5,.5,0,0,0,1)
        .multiply(mirror.projectionMatrix).multiply(mirror.matrixWorldInverse)
      // Oblique clipping at lake level. In reverse Z the far corner is at
      // z=0 and the near plane at z=w, rather than the legacy +w / -w.
      plane.normal.set(0,1,0);plane.constant=0
      plane.applyMatrix4(mirror.matrixWorldInverse)
      clip.set(plane.normal.x,plane.normal.y,plane.normal.z,plane.constant)
      mirror.projectionMatrixInverse.copy(mirror.projectionMatrix).invert()
      corner.set(Math.sign(clip.x),Math.sign(clip.y),mirror.reversedDepth?0:1,1).applyMatrix4(mirror.projectionMatrixInverse)
      clip.multiplyScalar((mirror.reversedDepth?-1:2)/clip.dot(corner))
      e[2]=clip.x;e[6]=clip.y;e[10]=clip.z+(mirror.reversedDepth?-1:1);e[14]=clip.w
      mirror.projectionMatrixInverse.copy(mirror.projectionMatrix).invert()
      const h=Math.min(reflection.height,Math.ceil((.613+.5*mirrorScale*horizon)*reflection.height))
      reflection.scissor.set(0,0,reflection.width,h)
      reflection.scissorTest=h<reflection.height
      const previous=renderer.getRenderTarget()
      renderer.setRenderTarget(reflection)
      renderer.render(scene,mirror)
      renderer.setRenderTarget(previous)
      water.visible=true
    },
    resize(w,h){
      const scale=settings.reflectionScale
      reflection.setSize(Math.max(1,Math.round(w*scale)),Math.max(1,Math.round(h*scale)))
      reflectedAt=-Infinity
    },
    dispose(){reflection.dispose();ripples.dispose()}
  }
}
