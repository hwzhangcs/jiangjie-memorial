import fs from 'node:fs'
import assert from 'node:assert/strict'
import { build } from 'esbuild'

const read = (path) => fs.readFileSync(path, 'utf8')
const data = (name) => JSON.parse(read('data/' + name + '.json'))
const shots = data('shots')
const boards = data('boards')
const { parts, triangles } = data('models')
const files = Object.fromEntries(Object.entries(parts).map(([key, value]) => [key, value.url]))

// Keep the published exhibit links and camera numbers in sync with the model.
assert.equal(shots.length, 46)
assert.equal(new Set(boards.map((b) => b.id)).size, 171)
assert.equal(
  Object.values(parts).reduce((n, part) => n + part.tri, 0),
  triangles,
)
const assets = new Set([
  'assets/mark.svg',
  'assets/title.png',
  'assets/paper.svg',
  'assets/mei.svg',
  'assets/directory.png',
])
for (const [i, shot] of shots.entries()) {
  assert.equal(shot.id, i + 1)
  for (const dir of ['images', 'thumb', 'cards']) assets.add(dir + '/' + shot.id + '.webp')
}
for (const b of boards) {
  assert.match(b.id, /^[JYK]\d+$/)
  if (b.original) assets.add('boards/' + b.id + '.webp')
}
for (const { url, textures } of Object.values(parts)) {
  for (const file of [url, ...textures]) {
    assert.match(file, /^(?:[a-z]+-)?[a-f0-9]{16}\.(glb|webp)$/)
    assets.add('models/' + file)
  }
}
for (const dir of ['assets', 'models', 'images', 'thumb', 'cards', 'boards'])
  fs.mkdirSync('dist/' + dir, { recursive: true })
for (const file of assets) fs.copyFileSync('public/' + file, 'dist/' + file)
const init =
  'window.modelFiles=' +
  JSON.stringify(files) +
  ';const shots=' +
  JSON.stringify(shots) +
  ';const boards=' +
  JSON.stringify(boards) +
  ';\n'
const scripts = ['stories.js', 'portal.js', 'reader-end.js'].map((file) => read('site/' + file))
fs.writeFileSync('dist/reader.js', [init, ...scripts].join('\n;\n'))
fs.writeFileSync(
  'dist/index.html',
  read('site/portal.html').replace('<footer>', () => read('site/media.html') + '<footer>'),
)
fs.copyFileSync('site/style.css', 'dist/style.css')
await build({
  define: { __WALK_GRID__: JSON.stringify(data('walk')) },
  entryPoints: ['site/view.js'],
  bundle: true,
  format: 'esm',
  target: 'es2022',
  minify: true,
  outfile: 'dist/scene.js',
})
fs.copyFileSync('node_modules/three/LICENSE', 'dist/THREE-LICENSE.txt')
fs.copyFileSync('node_modules/meshoptimizer/LICENSE.md', 'dist/meshoptimizer-license.md')
fs.copyFileSync('MEDIA.md', 'dist/MEDIA.md')
console.log(shots.length, 'views,', boards.length, 'exhibit records,', Object.keys(parts).length, 'model sections')
