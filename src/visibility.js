import { Frustum, Matrix4, Sphere, Vector3, DynamicDrawUsage } from 'three'
import { mirrorScale, waterHorizon } from './lake.js'

function sharesTransforms(mesh,first){
  if(mesh.instanceColor||mesh.morphTexture||mesh.count!==first.count||
    !mesh.matrixWorld.equals(first.matrixWorld))return false
  const a=first.instanceMatrix.array,b=mesh.instanceMatrix.array
  if(a!==b)for(let i=0;i<first.count*16;i++)if(a[i]!==b[i])return false
  return true
}

// One instancing batch can extend across all 2,797 metres of the Su Causeway.
// Keep the full set in memory. Submit only cells seen directly or in the lake,
// restoring the exact original matrices as the viewer moves. Include offscreen
// casters in the sun's frustum, including the first frame after a cut.
export function visibility(model,shadow){
  model.updateMatrixWorld(true)
  const batches=[]
  const position=new Vector3(), matrix=new Matrix4()
  for(const root of model.children){
    const meshes=[]
    root.traverse(obj=>{if(obj.isInstancedMesh)meshes.push(obj)})
    const first=meshes[0]
    if(!first||first.count<32||!meshes.every(mesh=>sharesTransforms(mesh,first)))continue
    let extent=0
    for(const mesh of meshes){
      const geom=mesh.geometry
      if(!geom.boundingSphere)geom.computeBoundingSphere()
      extent=Math.max(extent,geom.boundingSphere.center.length()+geom.boundingSphere.radius)
    }
    // All material primitives of an EXT_mesh_gpu_instancing node share one transform set.
    const grid=new Map()
    for(let i=0;i<first.count;i++){
      first.getMatrixAt(i,matrix)
      matrix.premultiply(first.matrixWorld)
      position.setFromMatrixPosition(matrix)
      const x=Math.floor(position.x/16), z=Math.floor(position.z/16)
      const key=x*1024+z
      let cell=grid.get(key)
      if(!cell){
        cell={bounds:new Sphere(position.clone(),0),ids:[],visible:true,shadow:true}
        grid.set(key,cell)
      }
      cell.ids.push(i)
      cell.bounds.radius=Math.max(cell.bounds.radius,cell.bounds.center.distanceTo(position)+extent*matrix.getMaxScaleOnAxis()+.5)
    }
    if(grid.size===1)continue
    const attribute=first.instanceMatrix
    attribute.setUsage(DynamicDrawUsage)
    const cells=Array.from(grid.values())
    for(const cell of cells){
      const packed=new Float32Array(cell.ids.length*16)
      for(let i=0;i<cell.ids.length;i++){
        const base=cell.ids[i]*16
        packed.set(attribute.array.subarray(base,base+16),i*16)
      }
      cell.data=packed
      delete cell.ids
    }
    const batch={cells,meshes,attribute,visible:first.count,shadow:first.count,casts:meshes.some(mesh=>mesh.castShadow)}
    for(const mesh of meshes){
      mesh.instanceMatrix=attribute
      mesh.frustumCulled=false
      // The shadow camera covers just the first contiguous prefix. Avoid
      // sending the remaining kilometres of visible trees through it.
      mesh.onBeforeShadow=()=>{mesh.count=batch.shadow}
      mesh.onAfterShadow=()=>{mesh.count=batch.visible}
    }
    batches.push(batch)
  }
  const frustum=new Frustum(),reflected=new Frustum(),direction=new Vector3(),mirror=new Sphere()
  const view=new Matrix4(),projection=new Matrix4(),sun=new Matrix4()
  let mist
  return (camera,density,shadowRefresh)=>{
    if(!batches.length)return
    camera.updateMatrixWorld()
    const movedSun=shadowRefresh||mist===undefined||!sun.equals(shadow.matrix)
    if(!movedSun&&mist===density&&view.equals(camera.matrixWorld)&&projection.equals(camera.projectionMatrix))return
    mist=density
    view.copy(camera.matrixWorld)
    projection.copy(camera.projectionMatrix)
    if(movedSun)sun.copy(shadow.matrix)
    direction.setFromMatrixColumn(view,2).negate().normalize()
    frustum.setFromProjectionMatrix(matrix.multiplyMatrices(projection,camera.matrixWorldInverse),camera.coordinateSystem,camera.reversedDepth)
    const water=waterHorizon(camera)>-1
    if(water){
      // Reflecting bounds cancels the mirror's horizontal reversal.
      // Include the overscan strip sampled by waves along the edge.
      const e=matrix.copy(projection).elements
      e[0]*=mirrorScale;e[5]*=mirrorScale;e[8]*=mirrorScale;e[9]*=mirrorScale
      reflected.setFromProjectionMatrix(matrix.multiply(camera.matrixWorldInverse),camera.coordinateSystem,camera.reversedDepth)
    }
    // The fog transmittance is below one part per million beyond this camera-space depth.
    const limit=Math.sqrt(-Math.log(1e-6))/density+camera.position.dot(direction)
    const casters=shadow.getFrustum()
    for(const batch of batches){
      const {cells,meshes,attribute}=batch
      let changed=false
      for(const cell of cells){
        const bounds=cell.bounds
        const casts=movedSun?batch.casts&&casters.intersectsSphere(bounds):cell.shadow
        let visible=casts||(bounds.center.dot(direction)-bounds.radius<limit&&frustum.intersectsSphere(bounds))
        if(!visible&&water){
          mirror.copy(bounds);mirror.center.y=-mirror.center.y
          visible=mirror.center.dot(direction)-mirror.radius<limit&&reflected.intersectsSphere(mirror)
        }
        if(visible!==cell.visible||casts!==cell.shadow){cell.visible=visible;cell.shadow=casts;changed=true}
      }
      if(!changed)continue
      let offset=0
      for(const cell of cells)if(cell.shadow){attribute.array.set(cell.data,offset);offset+=cell.data.length}
      batch.shadow=offset/16
      for(const cell of cells)if(cell.visible&&!cell.shadow){attribute.array.set(cell.data,offset);offset+=cell.data.length}
      batch.visible=offset/16
      for(const mesh of meshes)mesh.count=batch.visible
      if(offset){attribute.clearUpdateRanges();attribute.addUpdateRange(0,offset);attribute.needsUpdate=true}
    }
  }
}
