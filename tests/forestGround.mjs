import test from 'node:test'
import assert from 'node:assert/strict'
import { BufferGeometry,Float32BufferAttribute,Group,Mesh,MeshStandardMaterial } from 'three'
import { forestGround } from '../src/forestGround.js'

function slope(y){
  const geometry=new BufferGeometry()
  geometry.setAttribute('position',new Float32BufferAttribute([0,y,0, 0,y+4,48, 48,y,0],3))
  geometry.setIndex([0,1,2])
  return geometry
}
function retire(geometry){
  geometry.attributes.position.array=null
  geometry.index.array=null
}

test('dry woodland follows the triangle including mixed shoreline faces, not its bounds or the crowns',()=>{
  const model=new Group(),hills=new Group()
  hills.name='Hills'
  hills.position.set(-200,0,15)
  model.add(hills)
  hills.add(new Mesh(slope(-1),new MeshStandardMaterial({name:'woodland-autumn'})))
  hills.add(new Mesh(slope(14),new MeshStandardMaterial({name:'crown#41583c'})))
  const roof=new Mesh(slope(9),new MeshStandardMaterial({color:0x314a35}))
  roof.position.copy(hills.position)
  model.add(roof)
  model.updateMatrixWorld(true)
  const height=forestGround(model)
  assert.equal(height(-188,39),1)
  assert.equal(height(-188,21),undefined)
  assert.equal(height(-164,39),undefined)
  assert.equal(height.park(-188,39),undefined)
  height.swap(roof,slope(20))
  assert.equal(height.revision,0)
})

test('Su park detail and eviction track the active skin after upload releases both position and index',()=>{
  const model=new Group(),hills=new Group()
  hills.name='Hills'
  model.add(hills)
  const park=new Mesh(slope(1),new MeshStandardMaterial({color:0x314a35}))
  hills.add(park)
  model.updateMatrixWorld(true)
  const height=forestGround(model)
  retire(park.geometry)
  assert.equal(height.park(12,12),2)
  const detail=slope(5).translate(12,0,0)
  height.swap(park,detail)
  retire(detail)
  assert.equal(height(16,12),6)
  assert.equal(height.park(16,12),6)
  assert.equal(height(6,12),undefined)
  assert.equal(height.revision,1)
  height.swap(park,null)
  assert.equal(height(6,12),2)
  assert.equal(height.park(16,12),2)
  assert.equal(height.revision,2)
})
