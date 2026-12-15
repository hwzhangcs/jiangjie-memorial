import fs from 'node:fs'
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import sharp from 'sharp'
import { fileURLToPath } from 'node:url'
process.chdir(fileURLToPath(new URL('../', import.meta.url)))
const dest = 'public/models/'
fs.mkdirSync(dest, { recursive: true })
fs.mkdirSync('.work/site', { recursive: true })
const hash = (b) => createHash('sha256').update(b).digest('hex')
function open(file) {
  const b = fs.readFileSync(file),
    l = b.readUInt32LE(12)
  return [JSON.parse(b.toString('utf8', 20, 20 + l)), b.subarray(28 + l), hash(b)]
}
function binary(d, bin) {
  const h = Buffer.from(JSON.stringify(d)),
    pad = Buffer.alloc(-h.length & 3, 32)
  const n = h.length + pad.length
  const a = Buffer.from(new Uint32Array([0x46546c67, 2, n + 28 + bin.length, n, 0x4e4f534a]).buffer)
  return Buffer.concat([a, h, pad, Buffer.from(new Uint32Array([bin.length, 0x004e4942]).buffer), bin])
}
const [original, raw, source] = open(process.argv[2] || 'release/jiangjie.glb')
const groups = {
  court: [1, 6, 9, 10],
  walls: [2, 3],
  grounds: [4, 5, 12],
  roof: [8],
  ceiling: [8],
  forest: [7],
  green: [7],
  story: [11],
  heroes: [13],
  dorm: [14],
}
const report = { source, triangles: 0, parts: {} },
  cache = new Map()
let sum = 0
for (const [key, ids] of Object.entries(groups)) {
  const d = { ...original, nodes: [], scenes: [{ nodes: [] }] }
  function visit(i) {
    const o = { ...original.nodes[i] },
      n = d.nodes.push(o) - 1
    if (o.children) {
      if (o.name.startsWith('08 ')) o.children = o.children.filter((_, j) => (key === 'roof') === j < 5)
      if (o.name.startsWith('07 '))
        o.children = o.children.filter(
          (j) => (key === 'green') === (original.nodes[j].name === '沿阶草'),
        )
      o.children = o.children.map(visit)
    }
    return n
  }
  d.scenes[0].nodes = original.scenes[0].nodes
    .filter((i) => ids.includes(parseInt(original.nodes[i].name)))
    .map(visit)
  const input = `.work/site/${process.pid}-raw.glb`,
    output = `.work/site/${process.pid}-packed.glb`
  fs.writeFileSync(input, binary(d, raw))
  execFileSync('node_modules/.bin/gltfpack', [
    '-i',
    input,
    '-o',
    output,
    '-kn',
    '-cc',
    '-vp',
    '16',
    '-vpf',
    '-vt',
    '14',
  ])
  const [g, data] = open(output)
  const pics = g.images || []
  const needed = new Set(g.meshes.flatMap((m) => m.primitives).map((p) => p.material))
  const remap = new Map([...needed].map((id, i) => [id, i]))
  g.materials = [...needed].map((id) => g.materials[id])
  for (const m of g.meshes) for (const p of m.primitives) p.material = remap.get(p.material)
  const count = pics.length
  const first = g.bufferViews[count].extensions.EXT_meshopt_compression.byteOffset
  const textures = []
  for (const [i, pic] of pics.entries()) {
    if (pic.bufferView !== i) throw Error('Unexpected image order')
    const v = g.bufferViews[i],
      image = data.subarray(v.byteOffset || 0, (v.byteOffset || 0) + v.byteLength)
    const id = hash(image)
    if (!cache.has(id)) {
      const special = /字版|展板|铭牌|牌匾|^atlas-/.test(pic.name)
      const side = special ? 2048 : 1536
      const webp = await sharp(image)
        .resize(side, side, { fit: 'inside', withoutEnlargement: true })
        .webp({ quality: special ? 92 : 83, effort: 4 })
        .toBuffer()
      const uri = hash(webp).slice(0, 16) + '.webp'
      fs.writeFileSync(dest + uri, webp)
      cache.set(id, uri)
    }
    g.images[i] = { uri: cache.get(id) }
    textures.push(cache.get(id))
  }
  if (count) {
    g.extensionsUsed.push('EXT_texture_webp')
    g.extensionsRequired.push('EXT_texture_webp')
    for (const t of g.textures) {
      t.extensions = { EXT_texture_webp: { source: t.source } }
      delete t.source
    }
  }
  g.bufferViews = g.bufferViews.slice(count)
  for (const a of g.accessors) a.bufferView -= count
  for (const v of g.bufferViews) v.extensions.EXT_meshopt_compression.byteOffset -= first
  g.buffers[0].byteLength -= first
  const packed = binary(g, data.subarray(first)),
    url = key + '-' + hash(packed).slice(0, 16) + '.glb'
  fs.writeFileSync(dest + url, packed)
  const tri = g.meshes
    .flatMap((m) => m.primitives)
    .reduce((n, p) => n + g.accessors[p.indices].count / 3, 0)
  sum += tri
  report.parts[key] = { url, textures, tri }
  console.log(key, tri, packed.length, textures.length)
}
if (
  sum !==
  original.meshes
    .flatMap((m) => m.primitives)
    .reduce((n, p) => n + original.accessors[p.indices].count / 3, 0)
)
  throw Error('Triangle count mismatch')
report.triangles = sum
fs.writeFileSync('data/models.json', JSON.stringify(report, null, 2))
fs.unlinkSync(`.work/site/${process.pid}-raw.glb`)
fs.unlinkSync(`.work/site/${process.pid}-packed.glb`)
