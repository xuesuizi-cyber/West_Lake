import { Vector3 } from 'three'

// A swept lens, not a height map: the ground-floor shrine, stair opening,
// bell chamber and the water below a deck remain independently accessible.
// Coordinates of the construction solids are the Blender survey's (x,y,z).
export function clearance(solids) {
  const origin=new Vector3(),step=new Vector3(),normal=new Vector3()
  const margin=.27
  const boxes=[]
  for(let i=0;i<solids.length;i+=8){
    const u=solids[i+3],v=solids[i+4],a=solids[i+5]+margin,b=solids[i+6]+margin
    boxes.push({x:solids[i],y:solids[i+1],z:solids[i+2],u,v,a,b,h:solids[i+7]+margin,
      rx:Math.abs(u)*a+Math.abs(v)*b,ry:Math.abs(v)*a+Math.abs(u)*b})
  }
  // Slab intersections. An existing point on the expanded boundary can
  // always move away from it, including when entering an authored viewpoint.
  let enter,leave,axis,sign
  function slab(p,d,r,index) {
    if(Math.abs(d)<1e-10)return Math.abs(p)<=r
    const s=d<0?1:-1
    const first=(s*r-p)/d,last=(-s*r-p)/d
    if(first>enter){enter=first;axis=index;sign=s}
    leave=Math.min(leave,last)
    return enter<=leave
  }
  function constrain(start,end,slide=true){
    origin.copy(start);step.subVectors(end,start)
    // Slide the unused part of the request along the contacted plane.
    // At most three independent constraints can stop a 3-D translation.
    for(let i=0;i<3&&step.lengthSq()>1e-14;i++){
      const dx=step.x,dy=-step.z,dz=step.y
      let hit=1
      for(const box of boxes){
        const x=origin.x-box.x,y=-origin.z-box.y,z=origin.y-box.z
        if(Math.abs(x)>box.rx+Math.abs(dx)||Math.abs(y)>box.ry+Math.abs(dy)||Math.abs(z)>box.h+Math.abs(dz))continue
        enter=-Infinity;leave=hit
        const {u,v}=box
        if(!slab(z,dz,box.h,2)||!slab(u*x+v*y,u*dx+v*dy,box.a,0)||!slab(u*y-v*x,u*dy-v*dx,box.b,1))continue
        if(enter<0||enter>=hit)continue
        hit=enter
        if(axis===0)normal.set(sign*u,0,-sign*v)
        if(axis===1)normal.set(-sign*v,0,-sign*u)
        if(axis===2)normal.set(0,sign,0)
      }
      if(hit===1){origin.add(step);break}
      // Zoom and orbit must stop on their requested path rather than slide
      // away from the subject. Back off along the ray, never past its start.
      if(!slide){
        end.copy(origin).addScaledVector(step,Math.max(0,hit-.0001/step.length()))
        return false
      }
      origin.addScaledVector(step,hit).addScaledVector(normal,.0001)
      step.multiplyScalar(1-hit).addScaledVector(normal,-step.dot(normal))
    }
    end.copy(origin)
    return true
  }

  // Distance to the nearest expanded solid, capped to the braking horizon.
  // Query the same oriented volumes as the sweep, including roofs and decks.
  constrain.distance=(point,limit)=>{
    let best=limit*limit
    for(const box of boxes){
      const x=point.x-box.x,y=-point.z-box.y,z=point.y-box.z
      if(Math.abs(x)>box.rx+limit||Math.abs(y)>box.ry+limit||Math.abs(z)>box.h+limit)continue
      const a=Math.max(0,Math.abs(box.u*x+box.v*y)-box.a)
      const b=Math.max(0,Math.abs(box.u*y-box.v*x)-box.b)
      const h=Math.max(0,Math.abs(z)-box.h)
      best=Math.min(best,a*a+b*b+h*h)
      if(best===0)break
    }
    return Math.sqrt(best)
  }
  return constrain
}
