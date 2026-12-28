import { MeshoptDecoder } from 'meshoptimizer/decoder'

// One page in flight. Blob slices avoid copying a whole archive through the
// main thread when a page only needs a handful of its compressed ranges.
self.onmessage=async({data})=>{
  try{
    await MeshoptDecoder.ready
    const buffers=[]
    for(const [blob,count,stride,filter] of data){
      const bytes=new Uint8Array(await blob.arrayBuffer())
      const result=new Uint8Array(count*stride)
      MeshoptDecoder.decodeGltfBuffer(result,count,stride,bytes,buffers.length?'ATTRIBUTES':'INDICES',filter??'NONE')
      buffers.push(result.buffer)
    }
    self.postMessage(buffers,buffers)
  }catch(error){self.postMessage({error:String(error)})}
}
