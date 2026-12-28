import { defineConfig } from 'vite'
import { createHash } from 'node:crypto'
import { copyFileSync, existsSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'

const streamed = ['views','visitors','mips','lod','ktx']
for (const path of [...streamed.map(dir=>`public/${dir}`), 'public/gallery', 'public/sky.hdr']) {
  if (!existsSync(path)) throw new Error(`Missing ${path}. Run "npm run assets" before starting Vite.`)
}
const hash = bytes => createHash('sha256').update(bytes).digest('hex').slice(0,16)
const images = [...readdirSync('public'), ...['miniatures','gallery'].flatMap(dir=>readdirSync('public/'+dir).map(name=>`${dir}/${name}`))]
const art = Object.fromEntries(images.filter(name=>/\.(webp|woff2|png|jpg|hdr)$/.test(name)).map(name=>[name,`/${name}?v=${hash(readFileSync('public/'+name))}`]))
export default defineConfig({
  define: {
    __build__:JSON.stringify(process.env.GITHUB_SHA?.slice(0,12)||'local'),
    __art__:JSON.stringify(art),
    __sizes__:JSON.stringify(Object.fromEntries(Object.keys(art).map(name=>[name,statSync('public/'+name).size])))
  },
  plugins:[{
    name:'west-lake-offline',
    writeBundle(){
      copyFileSync('art/shore.json','dist/shore.json')
      const assets = [...Object.values(art), ...['assets',...streamed].flatMap(dir=>readdirSync(`dist/${dir}`).map(f=>`/${dir}/${f}`))]
      writeFileSync('dist/sw.js',`const assets=new Set(${JSON.stringify(assets)})\n`+readFileSync('src/worker.js','utf8'))
    },
    apply:'build'
  }]
})