import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import {
  closeSync, createWriteStream, existsSync, lstatSync, mkdirSync, mkdtempSync,
  openSync, readdirSync, readFileSync, readSync, renameSync, rmSync, statSync, writeFileSync,
} from 'node:fs'
import { dirname, join } from 'node:path'
import { pipeline } from 'node:stream/promises'

const releases = 'https://github.com/xuesuizi-cyber/West_Lake/releases/download'
const sources = {
  web: ['public/views', 'public/mips'],
  guests: ['public/visitors'],
  skies: ['public/*.hdr'],
  lod: ['public/lod'],
  ktx: ['public/ktx'],
  gallery: ['public/gallery'],
  models: ['models/*.blend'],
  art: ['textures', 'art'],
  renders: ['renders/*.png'],
}
const groups = {
  web: ['web', 'guests', 'skies', 'lod', 'ktx', 'gallery'],
  blender: ['models', 'art', 'skies'],
  renders: ['renders'],
  all: Object.keys(sources),
}

// Stream even the largest .blend files through one reusable buffer.
const buffer = Buffer.allocUnsafe(1024 * 1024)
function sha256(path) {
  const hash = createHash('sha256')
  const fd = openSync(path, 'r')
  try {
    let n
    while ((n = readSync(fd, buffer))) hash.update(buffer.subarray(0, n))
    return hash.digest('hex')
  } finally {
    closeSync(fd)
  }
}

function inventory(name, root = '.', packing = false) {
  const paths = []
  if (sources[name][0].startsWith('public/') && lstatSync(join(root, 'public'), { throwIfNoEntry: false })?.isSymbolicLink()) {
    throw new Error('Expected public/ to be a directory, not a link.')
  }
  function walk(dir, suffix) {
    const folder = join(root, dir)
    const info = lstatSync(folder, { throwIfNoEntry: false })
    if (!info) return
    if (!info.isDirectory()) throw new Error(`Expected a directory, not a file or link: ${folder}`)
    for (const entry of readdirSync(folder, { withFileTypes: true })) {
      const file = `${dir}/${entry.name}`
      if (entry.name.startsWith('.') || entry.name === '__pycache__' || file.endsWith('.npy')) continue
      if (file === 'textures/credits.json' || file === 'art/sound' || file === 'art/shore.json' || file === 'art/motion/cast.json') continue
      if (dir === 'art' && file.endsWith('.py')) continue
      if (suffix && !file.endsWith(suffix)) continue
      if (/[\r\n\\]/.test(file)) throw new Error(`Unsupported tar path: ${file}`)
      if (entry.isFile()) paths.push(file)
      else if (entry.isDirectory() && !suffix) walk(file)
      else throw new Error(`Unexpected link or non-asset: ${file}`)
    }
  }
  for (const source of sources[name]) {
    const [dir, suffix] = source.split('/*')
    const before = paths.length
    walk(dir, suffix)
    if (packing && paths.length === before) {
      throw new Error(`No assets in ${source}. Restore the full source tree before packing (npm run assets -- all).`)
    }
  }
  return Object.fromEntries(paths.sort().map(file => [file, sha256(join(root, file))]))
}

function tar(args, input) {
  execFileSync('tar', args, {
    input, stdio: ['pipe', 'inherit', 'inherit'],
    env: { ...process.env, COPYFILE_DISABLE: '1' },
  })
}

function save(path, data) {
  writeFileSync(`${path}.tmp`, JSON.stringify(data, null, 2) + '\n')
  renameSync(`${path}.tmp`, path)
}

function pack(tag, previous, temp) {
  mkdirSync('work/releases', { recursive: true })
  // Do not publish the workstation account or its extended file attributes.
  const owner = execFileSync('tar', ['--version'], { encoding: 'utf8' }).includes('bsdtar')
    ? ['--uid', '0', '--gid', '0', '--uname', 'root', '--gname', 'root']
    : ['--owner=0', '--group=0', '--numeric-owner']
  const manifest = {}
  for (const name of groups.all) {
    const files = inventory(name, '.', true)
    const old = previous[name]
    if (old && JSON.stringify(files) === JSON.stringify(old.files)) {
      console.log(`${name}: unchanged, retaining ${old.tag}`)
      manifest[name] = old
      continue
    }
    if (old?.tag === tag) throw new Error(`${name} changed. Choose a new release tag instead of replacing ${tag}.`)
    const file = `west-lake-${name}-${tag}.tar`
    const archive = join(temp, file)
    console.log(`Packing ${file}`)
    tar(['-cf', archive, '--format=ustar', ...owner, '-T', '-'], Object.keys(files).join('\n') + '\n')
    const bytes = statSync(archive).size
    if (bytes >= 2 ** 31) throw new Error(`${file} exceeds GitHub's release limit. Split the pack before publishing.`)
    manifest[name] = { file, tag, bytes, sha256: sha256(archive), files }
    renameSync(archive, join('work/releases', file))
  }
  save('assets.json', manifest)
}

async function extract(name, pack, temp) {
  const { file, tag, bytes } = pack
  const local = process.env.WEST_LAKE_ASSETS
  const archive = local ? join(local, file) : join('work', `${file}.part`)
  const offset = statSync(archive, { throwIfNoEntry: false })?.size || 0
  if (!local && offset < bytes) {
    const url = `${releases}/${tag}/${file}`
    console.log(`Downloading ${url} (${offset} of ${bytes} bytes already saved)`)
    const response = await fetch(url, { headers: offset ? { Range: `bytes=${offset}-` } : {} })
    if (!response.ok) throw new Error(`HTTP ${response.status} downloading ${url}. Check the release or set WEST_LAKE_ASSETS to a local archive directory.`)
    const append = response.status === 206
    if (append && response.headers.get('content-range') !== `bytes ${offset}-${bytes - 1}/${bytes}`) {
      throw new Error(`Unexpected byte range for ${file}.`)
    }
    await pipeline(response.body, createWriteStream(archive, { flags: append ? 'a' : 'w' }))
  }
  if (statSync(archive).size !== bytes || sha256(archive) !== pack.sha256) {
    if (!local) rmSync(archive)
    throw new Error(`Size or SHA-256 mismatch for ${file}. Get a fresh copy from release ${tag}.`)
  }
  const stage = join(temp, name)
  mkdirSync(stage)
  tar(['-xf', archive, '-C', stage])
  if (!local) rmSync(archive)
  if (JSON.stringify(inventory(name, stage)) !== JSON.stringify(pack.files)) {
    throw new Error(`${file} contents differ from assets.json. Check the published release.`)
  }
  return stage
}

async function restore(name, pack, temp) {
  const receipt = `work/installed-${name}.json`
  const installed = existsSync(receipt) ? JSON.parse(readFileSync(receipt, 'utf8')) : {}
  const current = inventory(name)
  const outdated = Object.keys(current).filter(file => current[file] !== pack.files[file])
  const missing = Object.keys(pack.files).filter(file => current[file] !== pack.files[file])
  // Only replace or prune content known to be an unedited previous installation.
  for (const file of outdated) {
    if (current[file] !== installed[file]) throw new Error(`Local or modified asset: ${file}. Move it out of the project before restoring ${name}.`)
  }
  if (missing.length || outdated.length) {
    const stage = missing.length && await extract(name, pack, temp)
    for (const file of outdated) {
      if (sha256(file) !== current[file]) throw new Error(`${file} changed during restore. Please back it up and retry.`)
      if (!pack.files[file]) rmSync(file)
    }
    for (const file of missing) {
      if (!current[file] && existsSync(file)) throw new Error(`${file} appeared during restore. Move it aside and retry.`)
      mkdirSync(dirname(file), { recursive: true })
      renameSync(join(stage, file), file)
    }
    if (stage) rmSync(stage, { recursive: true })
  }
  save(receipt, pack.files)
  console.log(`${name}: ${pack.tag} ready`)
}

const [, , action, arg, ...extra] = process.argv
const group = arg ?? 'web'
try {
  const valid = action === 'pack'
    ? /^v\d+\.\d+\.\d+(?:-[\w.-]+)?$/.test(arg)
    : action === 'restore' && Object.hasOwn(groups, group)
  if (!valid || extra.length) {
    throw new Error('Usage: npm run assets -- [web|blender|renders|all] or npm run assets:pack -- v1.0.0')
  }
  const manifest = existsSync('assets.json') ? JSON.parse(readFileSync('assets.json', 'utf8')) : {}
  mkdirSync('work', { recursive: true })
  const temp = mkdtempSync('work/assets-')
  try {
    if (action === 'pack') pack(arg, manifest, temp)
    else for (const name of groups[group]) {
      if (!manifest[name]) throw new Error(`Missing ${name} in assets.json. Restore the repository's release manifest.`)
      await restore(name, manifest[name], temp)
    }
  } finally {
    rmSync(temp, { recursive: true, force: true })
  }
} catch (error) {
  console.error(`Assets: ${error.message}`, error.cause?.message || '')
  process.exitCode = 1
}
