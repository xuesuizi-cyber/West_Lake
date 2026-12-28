// npm install --prefix work/texture-encoder --ignore-scripts @gpu-tex-enc/basis@1.16.4
// node tools/textureKtx.mjs    (or set BASISU to a local Basis Universal CLI)
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { chmodSync, existsSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import ladders from '../src/mobileMips.json' with { type: 'json' }

process.chdir(fileURLToPath(new URL('../', import.meta.url)))
const cli = process.env.BASISU || `work/texture-encoder/node_modules/@gpu-tex-enc/basis/bin/${process.platform}-${process.arch}/basisu${process.platform === 'win32' ? '.exe' : ''}`
if (!process.env.BASISU) chmodSync(cli, 0o755)
const manifest = 'src/textureKtx.json', output = 'public/ktx', staging = 'work/texture-encoder'
mkdirSync(staging, { recursive: true })
mkdirSync(output, { recursive: true })
const previous = existsSync(manifest) ? JSON.parse(readFileSync(manifest)) : {}
const selected = new Set(), excluded = new Set()
// Opt in only repeatable landscape finishes, never portraits, illustration,
// calligraphy, scan charts, transparent assets or linear material channels.
const finishes = /^(grass|pathStone|stone|wood|plaster|tile|bark|liverwort|soil|karst)$/
for (const model of readdirSync('public/views').filter(name => /^[0-9a-f]{20}\.gltf$/.test(name)).sort()) {
  const { materials, textures, images } = JSON.parse(readFileSync(`public/views/${model}`))
  for (const material of materials) {
    const pbr = material.pbrMetallicRoughness
    const color = pbr?.baseColorTexture
    for (const binding of [color, material.normalTexture, material.occlusionTexture, pbr?.metallicRoughnessTexture, material.emissiveTexture]) {
      if (!binding) continue
      const { uri, name } = images[textures[binding.index].source]
      if (binding === color && finishes.test(name) && (material.alphaMode ?? 'OPAQUE') === 'OPAQUE') selected.add(uri)
      else excluded.add(uri)
    }
  }
}
const result = {}
let inputBytes = 0, outputBytes = 0
for (const uri of [...selected].sort()) {
  if (excluded.has(uri)) continue
  const levels = ladders[uri]
  for (const [name, bytes, w, h] of levels.slice(1)) {
    if (result[name] || w !== h || w < 512 || w > 2048 || (w & (w - 1))) continue
    const path = `public/${name === uri ? 'views' : 'mips'}/${name}`
    if (name.endsWith('.png')) {
      const png = readFileSync(path)
      if (png[24] !== 8 || png[25] !== 2) continue
    } else if (!name.endsWith('.jpg')) continue
    const temp = `${staging}/${name}.ktx2`
    // UASTC + Zstd preserves the midrange detail most often on screen.
    // The largest JPEG masters are already smaller than UASTC; supply a
    // high-rate ETC1S alternative for motion, never for final close-ups.
    const codec = w === 1024 ? ['-uastc', '-uastc_level', '2', '-uastc_rdo_l', '1', '-uastc_rdo_m'] : ['-q', w === 512 ? '215' : '255']
    execFileSync(cli, ['-max_threads', '3', '-ktx2', '-mipmap', '-mip_srgb', ...codec, '-file', path, '-output_file', temp])
    const data = readFileSync(temp)
    const dfd = data.readUInt32LE(48)
    if (data.readUInt32LE(20) !== w || data.readUInt32LE(24) !== h || data.readUInt32LE(40) !== 1 + Math.log2(w) || data[dfd + 14] !== 2) throw new Error(`Invalid sRGB mip chain for ${name}`)
    if (data.length > bytes * .94) { rmSync(temp); continue }
    const file = createHash('sha256').update(data).digest('hex').slice(0, 20) + '.ktx2'
    renameSync(temp, `${output}/${file}`)
    result[name] = [file, data.length]
    inputBytes += bytes
    outputBytes += data.length
  }
}
if (!outputBytes) throw new Error('No eligible landscape textures')
writeFileSync(`${manifest}.tmp`, JSON.stringify(result) + '\n')
renameSync(`${manifest}.tmp`, manifest)
const live = new Set(Object.values(result).map(([file]) => file))
for (const [file] of Object.values(previous)) {
  if (/^[0-9a-f]{20}\.ktx2$/.test(file) && !live.has(file)) rmSync(`${output}/${file}`, { force: true })
}
console.log(`${live.size} KTX2 chains: ${inputBytes} → ${outputBytes} bytes`)
