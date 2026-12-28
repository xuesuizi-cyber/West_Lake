import { LoadingManager } from 'three'

// A long GPU-bound scene can outlive its service worker. Match immutable
// scene bytes directly, including on a first visit before the worker claims
// the page. The worker and page share one bucket and one eviction policy.
async function assetCache(){
  try{return await globalThis.caches?.open('west-lake-resources')}
  catch(error){
    if(error.name!=='SecurityError'&&error.name!=='InvalidStateError')throw error
    console.warn('Persistent storage is disabled; using the browser HTTP cache.')
  }
}

// The logical URI is the one referenced by glTF. On handhelds a prefiltered
// root travels first; the original is retained as the final mip level.
export async function fetchAssets(view,night,signal,report,ladders){
  const urls=new Map(), manager=new LoadingManager(),queue=[],chunks=new Map()
  const fields=new Set([...Object.values(view.cloth),view.visitors,view.clearance].filter(Boolean).map(f=>f.file))
  function enqueue(name,url,size){
    const levels=ladders?.[name]
    if(levels?.length>1){
      const [root,bytes]=levels[0]
      queue.push([url,'/mips/'+root,bytes])
    }else if(ladders&&name.endsWith('.bin')&&!fields.has(name))chunks.set(url,size)
    else queue.push([url,url,size])
  }
  for(const [name,size] of Object.entries(view.files))enqueue(name,'/views/'+name,size)
  for(const name of [view.sky,'ripples.webp',...(night?['lunar.jpg']:[])])enqueue(name,__art__[name],__sizes__[name])
  const total=queue.reduce((sum,[,,size])=>sum+size,0)+Array.from(chunks.values()).reduce((s,n)=>s+n,0)
  queue.sort((a,b)=>b[2]-a[2])
  const active=new Set(),cache=await assetCache()
  let loaded=0
  function release(){for(const url of urls.values())URL.revokeObjectURL(url);urls.clear()}
  function cancel(){for(const request of active)request.abort()}
  signal.throwIfAborted()
  signal.addEventListener('abort',cancel,{once:true})
  function download(url,size,update){
    return new Promise((resolve,reject)=>{
      const request=new XMLHttpRequest()
      request.open('GET',url)
      if(cache)request.setRequestHeader('X-Lake-Asset','1')
      request.responseType='blob'
      active.add(request)
      if(update)request.onprogress=e=>update(Math.min(size,e.loaded))
      request.onabort=()=>reject(new DOMException('Scene closed','AbortError'))
      request.onerror=()=>reject(new Error(`Cannot load ${url}`))
      request.onloadend=()=>active.delete(request)
      request.onload=()=>{
        if(request.status!==200||request.response.size!==size){
          reject(new Error(`${url}: HTTP ${request.status}, expected ${size} bytes, received ${request.response.size}`));return
        }
        resolve(request.response)
      }
      request.send()
    })
  }
  async function read(url,size,measured=false){
    signal.throwIfAborted()
    let received=0
    function update(bytes){
      loaded+=bytes-received
      received=bytes
      report(loaded,total)
    }
    const hit=await cache?.match(url,{ignoreVary:true})
    signal.throwIfAborted()
    let data=await hit?.blob()
    if(data?.size!==size){
      signal.throwIfAborted()
      data=await download(url,size,measured?update:null)
      if(cache)await cache.put(url,new Response(data)).catch(error=>{
        console.warn('Could not retain a scene asset on this device:',error.message)
      })
    }
    signal.throwIfAborted()
    if(measured)update(size)
    return data
  }
  const next=async()=>{
    while(queue.length){
      const [logical,url,size]=queue.shift()
      const data=await read(url,size,true)
      urls.set(logical,URL.createObjectURL(data))
    }
  }
  try{
    await Promise.all(Array.from({length:ladders?3:6},next))
    signal.throwIfAborted()
  }catch(error){
    queue.length=0
    cancel();release();throw error
  }
  manager.setURLModifier(url=>urls.get(url)??url)
  async function getChunk(url){
    // Never stage the entire 250+ MiB compressed crossing as one Blob or
    // ArrayBuffer. Only the current independently decodable span is live.
    const first=chunks.delete(url)
    const data=await read(url,view.files[url.slice('/views/'.length)],first)
    return data.arrayBuffer()
  }
  return {manager,release,getChunk,read,ladder:name=>ladders[name]}
}
