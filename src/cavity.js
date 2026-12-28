// Share one variant across baked architecture and actors, leaving unbaked
// meshes on the original finish. Contact shade travels with each vertex.
export function applyCavity(model){
  const variants=new Map()
  model.traverse(mesh=>{
    if(!mesh.isMesh||!mesh.geometry.hasAttribute('_cavity'))return
    const source=mesh.material
    if(!variants.has(source)){
      const m=source.clone(), key=source.customProgramCacheKey()
      m.customProgramCacheKey=()=>`cavity:${key}`
      m.onBeforeCompile=(shader,renderer)=>{
        source.onBeforeCompile(shader,renderer)
        shader.vertexShader=`attribute float _cavity;
          varying float vCavity;
          `+shader.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
            vCavity=_cavity;`)
        shader.fragmentShader='varying float vCavity;\n'+shader.fragmentShader.replace(
          '#include <aomap_fragment>',`#include <aomap_fragment>
            float cavity=clamp(vCavity,0.,1.);
            reflectedLight.indirectDiffuse*=1.-cavity*vec3(.76,.81,.84);
            reflectedLight.indirectSpecular*=1.-.61*cavity;
            reflectedLight.directDiffuse*=1.-.15*cavity*cavity;`)
      }
      variants.set(source,m)
    }
    mesh.material=variants.get(source)
  })
}
