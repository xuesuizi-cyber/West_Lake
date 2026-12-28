import { defineConfig } from 'vite'
import { createHash } from 'node:crypto'
import { copyFileSync, existsSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'

for (const path of ['public/views', 'public/visitors', 'public/mips', 'public/sky.hdr']) {
  if (!existsSync(path)) throw new Error(`Missing ${path}. Run "npm run assets" before starting Vite.`)
}
const hash = bytes => createHash('sha256').update(bytes).digest('hex').slice(0,16)
const images = [...readdirSync('public'), ...readdirSync('public/miniatures').map(name=>'miniatures/'+name)]
const art = Object.fromEntries(images.filter(name=>/\.(webp|woff2|png|jpg|hdr)$/.test(name)).map(name=>[name,`/${name}?v=${hash(readFileSync('public/'+name))}`]))
export default defineConfig({
  define: {
    __art__:JSON.stringify(art),
    __sizes__:JSON.stringify(Object.fromEntries(Object.keys(art).map(name=>[name,statSync('public/'+name).size])))
  },
  plugins:[{
    name:'west-lake-offline',
    writeBundle(){
      copyFileSync('art/shore.json','dist/shore.json')
      const assets = [...Object.values(art), ...['assets','views','visitors','mips'].flatMap(dir=>readdirSync(`dist/${dir}`).map(f=>`/${dir}/${f}`))]
      writeFileSync('dist/sw.js',`const assets=new Set(${JSON.stringify(assets)})\n`+readFileSync('src/worker.js','utf8'))
    },
    apply:'build'
  }]
})