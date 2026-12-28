import test from 'node:test'
import assert from 'node:assert/strict'
import { BufferGeometry, Float32BufferAttribute, Group, InstancedMesh, Matrix4, MeshStandardMaterial, Scene, Texture, Vector3 } from 'three'
import { woodland } from '../src/woodland.js'

function canopy(ribbons=false){
  const positions=[],indices=[]
  function quad(a,x){
    const k=positions.length/3,u=Math.cos(a),v=Math.sin(a)
    positions.push(x-u,-1,-v,x+u,-1,v,x+u,1,v,x-u,1,-v)
    indices.push(k,k+1,k+2,k,k+2,k+3)
  }
  for(let i=0;i<3;i++)quad(i*Math.PI/3,0)
  if(ribbons)for(let i=1;i<=3;i++)quad(0,i)
  const g=new BufferGeometry().setIndex(indices)
  g.setAttribute('position',new Float32BufferAttribute(positions,3))
  return g
}

function fixture(){
  const scene=new Scene(),model=new Group(),settings={tier:2}
  const tree=new InstancedMesh(canopy(true),new MeshStandardMaterial({name:'crownwillow',map:new Texture()}),2)
  tree.name='farwillow1'
  tree.position.set(-100,1,0)
  tree.setMatrixAt(0,new Matrix4().makeTranslation(15,2,0))
  tree.setMatrixAt(1,new Matrix4().makeTranslation(315,5,0))
  model.add(tree)
  const stand=woodland(scene,model,'su',{value:0},settings)
  const eye=new Vector3()
  function look(x,y,z){
    eye.set(x,y,z)
    stand.update({position:eye})
    const active=[]
    scene.traverseVisible(o=>{if(o.isInstancedMesh)active.push(o)})
    return active
  }
  return {look,tree,settings}
}

test('crossed crowns give way to dimensional boughs while adjacent willow ribbons survive',()=>{
  const {look,tree}=fixture()
  assert.deepEqual([...tree.geometry.attributes.isCrown.array],Array(12).fill(1).concat(Array(12).fill(0)))
  const close=look(-85,3,0)
  const blades=close.find(m=>m.material.name==='leaves')
  assert.ok(blades.count===1)
  blades.geometry.computeBoundingBox()
  const span=blades.geometry.boundingBox.getSize(new Vector3())
  assert.ok(Math.min(span.x,span.y,span.z)>1)
  const mid=look(-85,3,25)
  assert.ok(mid.some(m=>m.material.name==='foliage'))
  assert.ok(!mid.some(m=>m.material.name==='leaves'))
  const overhead=look(-85,48,0)
  assert.ok(overhead.some(m=>m.material.name==='foliage'))
  assert.ok(!overhead.some(m=>m.material.name==='floor'))
  assert.deepEqual(look(-85,200,0),[])
})

test('flights survive instance compaction and GPU upload; changing tier at rest reselects the grove',()=>{
  const {look,tree,settings}=fixture()
  tree.instanceMatrix.array.fill(0)
  tree.geometry.attributes.position.array=null
  const center=new Vector3(),matrix=new Matrix4()
  for(const [x,y] of [[-85,3],[215,6],[-85,3]]){
    const group=look(x,y,0).find(m=>m.material.name==='foliage')
    group.getMatrixAt(0,matrix)
    assert.deepEqual(center.setFromMatrixPosition(matrix).toArray(),[x,y,0])
  }
  settings.tier=0
  assert.deepEqual(look(-85,3,24),[])
  settings.tier=3
  assert.ok(look(-85,3,24).some(m=>m.material.name==='foliage'))
})
