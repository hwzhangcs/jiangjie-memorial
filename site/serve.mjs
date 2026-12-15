import { createServer } from 'node:http'
import { readFile, readdir } from 'node:fs/promises'
import { extname } from 'node:path'

const types = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript',
  '.css': 'text/css',
  '.glb': 'model/gltf-binary',
  '.webp': 'image/webp',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.md': 'text/plain; charset=utf-8',
  '.txt': 'text/plain',
}
const files = new Set(await readdir('dist', { recursive: true }))
createServer(async (req, res) => {
  const path = req.url.split('?')[0].slice(1) || 'index.html'
  const type = types[extname(path)]
  if (!files.has(path) || !type) return res.writeHead(404).end()
  try {
    const data = await readFile('dist/' + path)
    res.writeHead(200, { 'Content-Type': type }).end(data)
  } catch {
    res.writeHead(500).end()
  }
}).listen(4173, '127.0.0.1', () => console.log('http://127.0.0.1:4173/'))
