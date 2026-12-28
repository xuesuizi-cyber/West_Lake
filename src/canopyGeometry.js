import { Box3, BufferGeometry, Float32BufferAttribute, Vector3 } from 'three'

const up=new Vector3(0,1,0)

// Keep each material in a single indexed stream, including disconnected shoots.
function stream(){
  const positions=[],colors=[],uv=[],indices=[]
  function vertex(p,r,g,b){
    positions.push(p.x,p.y,p.z)
    colors.push(r,g,b)
    return positions.length/3-1
  }
  function quad(a,b,c,d){indices.push(a,b,c,a,c,d)}
  function geometry(){
    const mesh=new BufferGeometry()
    mesh.setAttribute('position',new Float32BufferAttribute(positions,3))
    mesh.setAttribute('color',new Float32BufferAttribute(colors,3))
    if(uv.length)mesh.setAttribute('uv',new Float32BufferAttribute(uv,2))
    mesh.setIndex(indices)
    mesh.computeVertexNormals()
    return mesh
  }
  return {vertex,quad,uv,indices,geometry}
}

function stem(wood,start,end,base,tip){
  const axis=new Vector3().subVectors(end,start).normalize()
  const side=new Vector3(-axis.z,0,axis.x).normalize()
  const point=new Vector3(),normal=new Vector3()
  for(let i=0;i<3;i++){
    normal.copy(side).applyAxisAngle(axis,i*2*Math.PI/3)
    const light=1+normal.y*.19
    const k=wood.vertex(point.copy(start).addScaledVector(normal,base),.095*light,.057*light,.033*light)
    wood.vertex(point.copy(end).addScaledVector(normal,tip),.164*light,.103*light,.054*light)
    if(i)wood.quad(k-2,k,k+1,k-1)
    if(i===2)wood.quad(k,k-4,k-3,k+1)
  }
}

// Alternate leaves along each shoot, with a raised midrib and a drooping tip.
function shoot(wood,leaves,start,end,random){
  stem(wood,start,end,.005,.001)
  const axis=new Vector3().subVectors(end,start).normalize()
  const side=new Vector3(-axis.z,0,axis.x).normalize()
  const root=new Vector3(),blade=new Vector3(),across=new Vector3(),point=new Vector3()
  for(let i=0;i<5;i++){
    root.lerpVectors(start,end,.32+i*.17)
    const length=.061+random()*.062
    blade.copy(side).applyAxisAngle(axis,random()*.95-.48).multiplyScalar(i%2?1:-1)
    blade.addScaledVector(axis,.44+i*.18).normalize().multiplyScalar(length)
    across.crossVectors(blade,up).normalize().multiplyScalar(length*(.17+random()*.1))
    const tone=.44+random()*.35+.1*root.y
    const k=leaves.vertex(root,tone*.55,tone*.63,tone*.48)
    point.copy(root).addScaledVector(blade,.43)
    point.y+=length*.12
    leaves.vertex(point,tone*1.16,tone*1.14,tone*.83)
    point.y-=length*.1
    leaves.vertex(point.add(across),tone*.87,tone*.92,tone*.79)
    leaves.vertex(point.addScaledVector(across,-2),tone*.76,tone*.84,tone*.71)
    point.copy(root).add(blade)
    point.y-=length*random()*.32
    leaves.vertex(point,tone*1.1,tone*1.08,tone*.89)
    leaves.indices.push(k,k+1,k+2,k+2,k+1,k+4,k,k+3,k+1,k+1,k+3,k+4)
  }
}

// The glTF plates have their stalk just left of bottom centre (v runs down).
// Roll the two wings back from the spine, twisting from base to growing tip.
function fan(surface,wood,leaves,bounds,root,angle,reach,rise,random,detailRandom){
  const radial=new Vector3(Math.cos(angle),0,Math.sin(angle))
  const side=new Vector3(-radial.z,0,radial.x)
  const axis=radial.clone().multiplyScalar(reach).addScaledVector(up,rise)
  const normal=new Vector3().crossVectors(side,axis).normalize()
  const tip=root.clone().add(axis)
  axis.normalize()
  const width=.49+random()*.26
  const skew=random()-.5,twist=random()-.5,mirror=random()<.5
  const joint=root.clone().lerp(tip,.5).addScaledVector(normal,.11+random()*.14).addScaledVector(side,skew*.32)
  if(!leaves)stem(wood,root,joint,.014,.006)
  const tone=.88+random()*.21
  const point=new Vector3(),wing=new Vector3()
  for(let row=0;row<3;row++){
    const center=row===0?root:row===1?joint:tip
    wing.copy(side).applyAxisAngle(axis,skew*.72+(row-1)*twist)
    for(let col=-1;col<=1;col++){
      point.copy(center)
      if(!row)point.lerp(joint,-.14)
      if(col){
        point.addScaledVector(wing,col*width*(row===1?1:.72+random()*.21))
        point.addScaledVector(normal,-width*(.21+random()*.29))
        point.addScaledVector(axis,random()*.2-.1)
      }
      const value=tone*(.69+row*.15+point.y*.12+random()*.12)
      bounds.expandByPoint(point)
      if(!leaves){
        fanVertex(surface,point,value,row,col,mirror)
      }else if(row===2){
        const end=point.clone().lerp(tip,col?.42:.06).lerp(joint,.17+detailRandom()*.16)
        end.addScaledVector(normal,.035+detailRandom()*.065)
        shoot(wood,leaves,joint,end,detailRandom)
        if(col)lateral(surface,joint,end,normal,wing,col,detailRandom)
      }
    }
  }
}

function fanVertex(surface,point,value,row,col,mirror){
  const k=surface.vertex(point,value*(.95+row*.04),value,value*(1.02-row*.05))
  surface.uv.push(col===0?.44:(mirror?1-col:1+col)*.5,1-row*.5)
  if(row&&col>-1)surface.quad(k-4,k-3,k,k-1)
}

// The side shoots carry smaller, more steeply banked tufts above the main fan.
function lateral(surface,start,end,normal,wing,sign,random){
  const point=new Vector3()
  const width=.095+random()*.056
  for(let row=0;row<3;row++){
    for(let col=-1;col<=1;col++){
      point.lerpVectors(start,end,row*.46+.06)
      point.addScaledVector(wing,width*col*(row===1?1:.68))
      point.addScaledVector(normal,width*(sign*col*.78+(row===1?.52:0)))
      fanVertex(surface,point,.84+row*.11+random()*.18,row,col,sign<0)
    }
  }
}

// Near is additive. Replay the same eleven fans for growth points and bounds,
// consuming fine-detail randomness separately so every fork meets its parent.
export function canopyGeometry(detail,seed){
  let state=(seed+1)*7919,fine=state*17
  const random=()=>((state=Math.imul(state,1664525)+1013904223)>>>0)/4294967296
  const detailRandom=()=>((fine=Math.imul(fine,1664525)+1013904223)>>>0)/4294967296
  const surface=stream(),wood=stream(),tips=detail==='near'?stream():null
  const base=new Vector3(0,-.83,0),leader=new Vector3(random()*.28-.14,.23,random()*.28-.14)
  const bounds=new Box3()
  if(!tips)stem(wood,base,leader,.034,.013)
  const root=new Vector3()
  for(let i=0;i<11;i++){
    const tier=i<4?0:i<8?1:2
    root.lerpVectors(base,leader,.26+tier*.27+random()*.19)
    const angle=i*2.399963+seed*1.37+random()*.57
    const reach=(tier===2?.32:.78)+random()*.33
    const rise=(tier===0?-.45:tier===1?.26:.75)+random()*.33
    fan(surface,wood,tips,bounds,root,angle,reach,rise,random,detailRandom)
  }
  const foliage=surface.geometry(),branches=wood.geometry(),leaves=tips?tips.geometry():null
  // Bias smooth fan normals towards their shared envelope instead of lighting
  // every twist as a separate hard fold. Keep the same bounds across LODs.
  const {position,normal}=foliage.attributes
  const n=new Vector3(),out=new Vector3()
  for(let i=0;i<position.count;i++){
    n.fromBufferAttribute(normal,i)
    out.fromBufferAttribute(position,i).normalize()
    n.addScaledVector(out,.66).normalize()
    normal.setXYZ(i,n.x,n.y,n.z)
  }
  const center=bounds.getCenter(new Vector3())
  const size=bounds.getSize(new Vector3())
  for(const mesh of [foliage,branches,leaves]){
    if(!mesh)continue
    mesh.translate(-center.x,-center.y,-center.z)
    mesh.scale(2/size.x,2/size.y,2/size.z)
  }
  return {foliage,branches,leaves}
}
