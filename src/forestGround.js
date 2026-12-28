import { Vector3 } from 'three'

// relief.py submerges the authored clearings and leaves a low shoulder under
// the Jinsha garden. Test the interpolated surface, not all three vertices:
// the same triangles also carry the dry edge of the bank.
const waterline=.16

function surface(geometry,matrix){
  const {position}=geometry.attributes,index=geometry.index
  const points=new Float32Array(position.count*3),point=new Vector3()
  let left=Infinity,right=-Infinity,top=Infinity,bottom=-Infinity
  for(let i=0;i<position.count;i++){
    point.fromBufferAttribute(position,i).applyMatrix4(matrix).toArray(points,i*3)
    left=Math.min(left,points[i*3]);right=Math.max(right,points[i*3])
    top=Math.min(top,points[i*3+2]);bottom=Math.max(bottom,points[i*3+2])
  }
  const count=index?index.count:position.count
  const Index=position.count<=65536?Uint16Array:Uint32Array
  const faces=new Index(count)
  if(index)faces.set(index.array)
  else for(let i=0;i<count;i++)faces[i]=i

  // Each primitive spans up to 20 km, except the much finer Su park strip.
  // Bound the grid independently per page, and store only packed triangle
  // IDs in each cell. Prefix sums double as the write cursors on pass two.
  const cell=Math.max(12,(right-left)/192,(bottom-top)/192)
  const width=1+Math.floor((right-left)/cell),rows=1+Math.floor((bottom-top)/cell)
  const offsets=new Uint32Array(width*rows+1)
  function fill(ids){
    for(let i=0;i<count;i+=3){
      const a=faces[i]*3,b=faces[i+1]*3,c=faces[i+2]*3
      if(Math.max(points[a+1],points[b+1],points[c+1])<=waterline)continue
      const x0=Math.floor((Math.min(points[a],points[b],points[c])-left)/cell)
      const x1=Math.floor((Math.max(points[a],points[b],points[c])-left)/cell)
      const z0=Math.floor((Math.min(points[a+2],points[b+2],points[c+2])-top)/cell)
      const z1=Math.floor((Math.max(points[a+2],points[b+2],points[c+2])-top)/cell)
      for(let z=z0;z<=z1;z++)for(let j=z*width+x0;j<=z*width+x1;j++){
        if(ids)ids[--offsets[j]]=i/3
        else offsets[j]++
      }
    }
  }
  fill(null)
  for(let i=1;i<offsets.length;i++)offsets[i]+=offsets[i-1]
  const Id=count/3<=65536?Uint16Array:Uint32Array
  const ids=new Id(offsets[offsets.length-1])
  fill(ids)
  return {left,right,top,bottom,cell,width,offsets,ids,faces,points}
}

function sample(page,x,z,best){
  const {left,right,top,bottom,cell,width,offsets,ids,faces,points}=page
  if(x<left||x>right||z<top||z>bottom)return best
  const bin=Math.floor((x-left)/cell)+width*Math.floor((z-top)/cell)
  for(let i=offsets[bin];i<offsets[bin+1];i++){
    const j=ids[i]*3,a=faces[j]*3,b=faces[j+1]*3,c=faces[j+2]*3
    const dx=x-points[a],dz=z-points[a+2]
    const bx=points[b]-points[a],bz=points[b+2]-points[a+2]
    const cx=points[c]-points[a],cz=points[c+2]-points[a+2]
    const area=bx*cz-bz*cx
    if(!area)continue
    const u=(dx*cz-dz*cx)/area,v=(dz*bx-dx*bz)/area
    if(u<0||v<0||u+v>1)continue
    best=Math.max(best,(1-u-v)*points[a+1]+u*points[b+1]+v*points[c+1])
  }
  return best
}

// Build before releaseAfterUpload. Neither the lookup nor the page switch
// holds a mesh, geometry, attribute or view into the original GLTF buffers.
export function forestGround(model){
  const pages=[],byMesh=new Map()
  const tower=model.getObjectByName('DistantXizhao')?.getWorldPosition(new Vector3())
  let park
  model.getObjectByName('Hills')?.traverse(mesh=>{
    if(!mesh.isMesh||mesh.isInstancedMesh)return
    const {name,color}=mesh.material
    const near=name==='#314a35'||(!name&&color?.getHex()===0x314a35)
    if(!near&&!name?.startsWith('woodland-'))return
    const base=surface(mesh.geometry,mesh.matrixWorld)
    const page={base,current:base}
    if(near)park=page
    pages.push(page)
    byMesh.set(mesh.id,page)
  })
  function height(x,z){
    // The distant pagoda's 31 m terrace is levelled, not cut out of Hills.
    if(tower&&(x-tower.x)**2+(z-tower.z)**2<31*31)return
    let y=waterline
    for(let i=0;i<pages.length;i++)y=sample(pages[i].current,x,z,y)
    if(y>waterline)return y
  }
  height.park=(x,z)=>{
    if(!park)return
    const y=sample(park.current,x,z,waterline)
    if(y>waterline)return y
  }
  height.revision=0
  height.swap=(mesh,geometry)=>{
    const page=byMesh.get(mesh.id)
    if(!page)return
    page.current=geometry?surface(geometry,mesh.matrixWorld):page.base
    height.revision++
  }
  return height
}
