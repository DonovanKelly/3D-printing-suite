import http from 'node:http'
import { createReadStream } from 'node:fs'
import { stat } from 'node:fs/promises'

const files = new Map([
  ['/', 'text/html; charset=utf-8'],
  ['/index.html', 'text/html; charset=utf-8'],
  ['/room.glb', 'model/gltf-binary'],
  ['/overview.jpg', 'image/jpeg'],
  ['/inside.jpg', 'image/jpeg'],
  ['/kitchen.jpg', 'image/jpeg'],
  ['/laundry.jpg', 'image/jpeg'],
])
const port = Number(process.env.PORT || 4173)
http
  .createServer(async (req, res) => {
    const path = req.url.split('?')[0]
    if (!files.has(path)) return res.writeHead(404).end()
    const file = new URL(path === '/' ? 'index.html' : '.' + path, import.meta.url)
    const info = await stat(file).catch(() => null)
    if (!info) return res.writeHead(404).end()
    res.writeHead(200, {
      'Content-Type': files.get(path),
      'Content-Length': info.size,
      'Cache-Control': 'no-store',
    })
    createReadStream(file).pipe(res)
  })
  .listen(port, '127.0.0.1', () => console.log('Room viewer at http://localhost:' + port))
