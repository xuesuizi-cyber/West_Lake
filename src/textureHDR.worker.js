import { HDRLoader } from 'three/addons/loaders/HDRLoader.js'

self.onmessage=({data:buffer})=>{
  const {data,width,height,type}=new HDRLoader().parse(buffer)
  self.postMessage({data,width,height,type},[data.buffer])
}
