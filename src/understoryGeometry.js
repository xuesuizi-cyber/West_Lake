import { BufferGeometry, Color, Float32BufferAttribute } from 'three'

const {sin,cos,PI}=Math
const turn=2*PI
const golden=PI*(3-Math.sqrt(5))

// Adjacent rings share vertices, keeping the silhouette irregular without
// splitting the lighting at every triangle. Colors are linear in the buffer.
function surface(){
  const positions=[],colors=[],indices=[]
  function vertex(x,y,z,color,shade=1){
    colors.push(color.r*shade,color.g*shade,color.b*shade)
    return positions.push(x,y,z)/3-1
  }
  function band(lower,upper,n){
    for(let i=0;i<n;i++){
      const j=(i+1)%n
      indices.push(lower+i,upper+i,lower+j,lower+j,upper+i,upper+j)
    }
  }
  function cap(base,tip,n){
    for(let i=0;i<n;i++)indices.push(base+i,tip,base+(i+1)%n)
  }
  function finish(){
    const geometry=new BufferGeometry()
    geometry.setAttribute('position',new Float32BufferAttribute(positions,3))
    geometry.setAttribute('color',new Float32BufferAttribute(colors,3))
    geometry.setIndex(indices)
    geometry.computeVertexNormals()
    return geometry
  }
  return {vertex,band,cap,indices,finish}
}

function tree(winter,random){
  const {vertex,band,cap,finish}=surface()
  const bark=new Color(winter?0x665d58:0x69503b)
  const foot=new Color(winter?0x514b48:0x484531)
  // Keep the grain aligned up the bole as it twists. Root sections are
  // vertical instead, so the buttresses have a raised spine at ground level.
  function limb(path,sides,rootAngle){
    const root=rootAngle!==undefined
    const phase=root?0:random()*turn
    let previous
    for(let k=0;k<path.length-1;k++){
      const [x,y,z,r]=path[k]
      let base
      for(let i=0;i<sides;i++){
        const a=phase+turn*i/sides+.08*k
        const radius=r*(.86+.12*sin(i*4+phase)+.23*random())
        const u=radius*cos(a),v=radius*sin(a)
        const shade=(.82+.24*sin(i*4+phase)+.26*random())*(y<0?.54:1)
        const index=root
          ?vertex(x-u*sin(rootAngle),y+v,z+u*cos(rootAngle),foot,shade)
          :vertex(x+u,y,z+v,y<.055?foot:bark,shade)
        if(!i)base=index
      }
      if(k)band(previous,base,sides)
      previous=base
    }
    const [x,y,z]=path.at(-1)
    cap(previous,vertex(x,y,z,root?foot:bark),sides)
  }

  const phase=random()*turn
  const lean=.025+.04*random()
  const bole=[[0,-.065,0,.067],[0,0,0,.069],[0,.085,0,.048]]
  for(let i=0;i<4;i++){
    const a=phase+i*.69
    const offset=lean*(.55+.45*sin(i+.3))
    bole.push([cos(a)*offset,.24+i*.152,sin(a)*offset,.04-i*.006])
  }
  bole.push([.018*cos(phase),.865,.018*sin(phase),.012],[0,1,0])
  limb(bole,7)
  for(let i=0;i<4;i++){
    const [x,y,z]=bole[3+i]
    const a=phase+i*golden+random()*.42
    const reach=.18+.09*random(),top=.85+.14*random()
    const point=(d,h,sway,r)=>[x+d*cos(a+sway),y+(top-y)*h,z+d*sin(a+sway),r]
    const elbow=point(reach*.64,.49,.14,.014)
    limb([[x,y,z,.025-i*.002],point(reach*.32,.17,-.1,.018),elbow,
      point(reach*.81,.78,.03,.008),point(reach,1,-.09)],4)
    limb([elbow,point(reach*.82,.66,.45,.006),point(reach*.92,.91,.69)],3)
  }
  for(let i=0;i<5;i++){
    const a=phase+i*turn/5+.45*random(),d=.115+.075*random()
    limb([[.021*cos(a),.048,.021*sin(a),.039],
      [.54*d*cos(a),.003,.54*d*sin(a),.024],[d*cos(a+.16),-.069,d*sin(a+.16)]],4,a)
  }
  return finish()
}

function ground(winter,random){
  const {vertex,indices,band,cap,finish}=surface()
  const stem=new Color(winter?0x66594d:0x53502d)
  const leaf=new Color(winter?0x4c6057:0x49642e)
  const shoot=new Color(winter?0x97a69b:0x94a84b)
  const grass=new Color(winter?0x928568:0x75823d)
  const straw=new Color(winter?0xd3c9af:0xb4b765)
  const slate=new Color(winter?0x666867:0x696353)
  const moss=new Color(winter?0x94a3a5:0x687342)
  const crest=new Color(winter?0xe6eef1:0x929059)
  const phase=random()*turn
  const x=.72*cos(phase),z=.72*sin(phase)
  // Sink all bases below the local tangent plane to meet descending terrain.
  // Six woody shoots carry alternating, folded lanceolate leaves.
  for(let i=0;i<6;i++){
    const a=phase+i*golden,dx=cos(a),dz=sin(a)
    const spread=.23+.24*random(),height=.46+.36*random()
    let base
    for(let j=0;j<3;j++){
      const angle=j*turn/3
      const index=vertex(x+.025*cos(angle),-.43,z+.025*sin(angle),stem,.48)
      if(!j)base=index
    }
    for(let j=0;j<3;j++){
      const angle=j*turn/3
      vertex(x+.013*cos(angle),.04,z+.013*sin(angle),stem)
    }
    band(base,base+3,3)
    cap(base+3,vertex(x+spread*dx,height,z+spread*dz,stem),3)
    for(let j=0;j<14;j++){
      const t=.16+.062*j
      const bx=x+t*spread*dx,by=.04+(height-.04)*t,bz=z+t*spread*dz
      const angle=a+(j%2?1:-1)*(.38+random()*1.53)
      const u=cos(angle),v=sin(angle),length=.13+.115*random()
      const w=length*(.18+.1*random()),rise=.03+.1*random()
      const mx=bx+.5*length*u,my=by+rise*.72,mz=bz+.5*length*v
      const shade=.55+.53*t+.18*random()
      const b=vertex(bx,by,bz,leaf,.52)
      vertex(mx-w*v,my,mz+w*u,leaf,shade)
      vertex(mx,my+w*.46,mz,shoot,shade*.76)
      vertex(mx+w*v,my-w*.25,mz-w*u,leaf,shade*.81)
      vertex(bx+length*u,by+rise-.052*random(),bz+length*v,shoot,shade)
      indices.push(b,b+1,b+2,b,b+2,b+3,b+1,b+4,b+2,b+2,b+4,b+3)
    }
  }

  for(let i=0;i<7;i++){
    const angle=phase+(i+1)*golden,d=.48+.61*random()
    const cx=d*cos(angle),cz=d*sin(angle)
    for(let j=0;j<7;j++){
      const a=j*golden+random(),u=cos(a),v=sin(a)
      const length=.16+.29*random(),h=.14+.25*random(),w=.012+.015*random()
      const shade=.65+.43*random()
      function fold(distance,y,width,tone){
        const px=cx+u*distance,pz=cz+v*distance
        const edge=vertex(px-v*width,y,pz+u*width,grass,tone*.78)
        vertex(px-u*width*.53,y+width*.4,pz-v*width*.53,grass,tone*1.2)
        vertex(px+v*width,y,pz-u*width,grass,tone)
        return edge
      }
      const b=fold(.045,-.48,w,.25)
      fold(.071,h*.28,w,shade*.71)
      fold(length*.59,h,w*.72,shade)
      for(let k=b;k<b+6;k+=3){
        indices.push(k,k+3,k+1,k+1,k+3,k+4,k+1,k+4,k+2,k+2,k+4,k+5)
      }
      const tip=vertex(cx+length*u,h*(.66+.55*random()),cz+length*v,straw,shade)
      indices.push(b+6,tip,b+7,b+7,tip,b+8)
    }
  }

  // Broken stone shoulders expose dark mineral sides below moss or snow.
  for(let i=0;i<5;i++){
    const a=phase+2.1+.54*i+random()*.35,d=.47+.66*random()
    const cx=d*cos(a),cz=d*sin(a),r=.1+.23*random(),h=r*(.5+.53*random())
    let base
    for(let j=0;j<7;j++){
      const angle=a+j*turn/7
      const u=r*cos(angle)*(.74+.43*random()),v=r*sin(angle)*(.56+.35*random())
      const index=vertex(cx+u,-.56,cz+v,slate,.38)
      if(!j)base=index
      vertex(cx+u,h*(.15+.42*random()),cz+v,slate,.66+.41*random())
      vertex(cx+u*.65+r*.12,h*(.64+.34*random()),cz+v*.65,random()<.7?moss:crest)
    }
    const top=vertex(cx+r*.2,h,cz,crest)
    for(let j=0;j<7;j++){
      const p=base+3*j,q=base+3*((j+1)%7)
      indices.push(p,p+1,q,q,p+1,q+1,p+1,p+2,q+1,q+1,p+2,q+2,p+2,top,q+2)
    }
  }
  return finish()
}

export function understoryGeometry(winter,seed){
  let state=Math.imul(seed+1,0x9e3779b9)
  function random(){
    state=(Math.imul(state,1664525)+1013904223)>>>0
    return state/4294967296
  }
  return {trunk:tree(winter,random),floor:ground(winter,random)}
}
