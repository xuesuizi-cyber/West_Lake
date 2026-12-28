import test from 'node:test'
import assert from 'node:assert/strict'
import { quality,capability } from '../src/quality.js'
import { readResource } from '../src/resource.js'

const mac={initial:2,ceiling:3,touch:false,maxSize:16384,floatTargets:true,samples:[4,2]}
function frames(q,n,ms,interval=1/60){
  for(let i=0;i<n;i++)q.observe(interval,ms,true)
}
test('steady frames, not a single compilation spike, promote an Air to the full pipeline',()=>{
  const q=quality('moon',mac)
  frames(q,180,10);frames(q,1,160,.25)
  assert.equal(q.settings.tier,2)
  frames(q,420,11)
  assert.equal(q.settings.tier,3)
  assert.equal(q.settings.reflectionScale,1)
  assert.equal(q.settings.msaa,4)
  frames(q,270,40,1/25)
  assert.ok(q.settings.tier<3)
})
test('manual ultra retains display pixels, but a failed session observes the recovery ceiling',()=>{
  const q=quality('su',mac,'ultra')
  frames(q,480,70,1/14)
  assert.equal(q.settings.pixels,Infinity)
  const safe=quality('su',mac,'ultra',0)
  assert.equal(safe.settings.msaa,0)
  assert.equal(safe.settings.post,0)
  safe.select('auto');frames(safe,1600,6)
  assert.equal(safe.settings.tier,0)
})
test('no unsupported MSAA count; a software renderer does not allocate floating point film by default',t=>{
  const original=Object.getOwnPropertyDescriptor(globalThis,'matchMedia')
  Object.defineProperty(globalThis,'matchMedia',{configurable:true,value:()=>({matches:false})})
  t.after(()=>original?Object.defineProperty(globalThis,'matchMedia',original):delete globalThis.matchMedia)
  const caps=capability({MAX_TEXTURE_SIZE:1,MAX_RENDERBUFFER_SIZE:2,getParameter:n=>n===1?8192:n===2?4096:'SwiftShader',
    getExtension:name=>name==='WEBGL_debug_renderer_info'?{UNMASKED_RENDERER_WEBGL:3}:null,getInternalformatParameter:()=>[4]})
  const q=quality('su',caps)
  assert.equal(q.settings.tier,0);assert.equal(q.settings.floatTargets,false)
  assert.equal(quality('moon',{...mac,samples:[4]},'high').settings.msaa,0)
})
test('a shared texture downloads once per active load and cancelling another request stays independent',async t=>{
  const signal=new AbortController().signal
  const get=t.mock.method(globalThis,'fetch',async()=>new Response('shared'))
  const a=readResource('/shared',6,signal),b=readResource('/shared',6,signal)
  await assert.rejects(readResource('/shared',6,AbortSignal.abort()),{name:'AbortError'})
  assert.equal(await (await a).text(),'shared');assert.equal(await (await b).text(),'shared')
  assert.equal(get.mock.callCount(),1)
})
