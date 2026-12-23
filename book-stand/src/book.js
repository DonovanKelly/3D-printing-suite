import * as T from 'three'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'

// Draw neutral page markings for the framing check. The binding is at x = 0.
function pageMap() {
  const sheet = document.createElement('canvas')
  sheet.width = 2048
  sheet.height = 1440
  const ctx = sheet.getContext('2d')
  ctx.fillStyle = '#fffaf0'
  ctx.fillRect(0, 0, 2048, 1440)
  for (const offset of [0, 1024]) {
    ctx.save()
    ctx.translate(offset, 0)
    ctx.fillStyle = '#45605e'
    ctx.textAlign = 'center'
    ctx.font = '32px Georgia, serif'
    ctx.fillText(offset ? 'A T L A S   O F   F O R M S' : 'F I E L D   N O T E S', 512, 95)
    ctx.fillRect(108, 128, 808, 3)
    ctx.fillText(offset ? '43' : '42', 512, 1368)
    if (!offset) {
      ctx.font = 'italic 78px Georgia, serif'
      ctx.fillText('The open sea', 512, 277)
      ctx.strokeStyle = '#447b79'
      ctx.lineWidth = 4
      for (let i = 0; i < 90; i++) {
        const a = (i * Math.PI) / 15
        ctx.beginPath()
        ctx.ellipse(
          512 + Math.cos(a) * i * 2,
          625 + Math.sin(a) * i * 1.8,
          65 + i,
          15 + i * 0.47,
          a,
          0,
          Math.PI * 2,
        )
        ctx.stroke()
      }
    }
    for (let y = offset ? 206 : 953, line = 0; y < 1280; y += 43, line++) {
      const end = line % 8 === 6 ? 595 : 916
      for (let x = line % 8 === 7 ? 165 : 108; x < end - 24; ) {
        const length = Math.min(34 + Math.abs(Math.sin(x * y)) * 79, end - x)
        ctx.fillStyle = '#647370'
        ctx.fillRect(x, y, length, 12)
        x += length + 15
      }
    }
    ctx.restore()
  }
  const fold = ctx.createLinearGradient(775, 0, 1273, 0)
  for (const [pos, opacity] of [
    [0, 0],
    [0.35, 0.05],
    [0.47, 0.21],
    [0.5, 0.48],
    [0.55, 0.17],
    [0.7, 0.04],
    [1, 0],
  ]) {
    fold.addColorStop(pos, 'rgba(64,45,25,' + opacity + ')')
  }
  ctx.fillStyle = fold
  ctx.fillRect(775, 0, 498, 1440)
  const map = new T.CanvasTexture(sheet)
  map.anisotropy = 4
  map.colorSpace = T.SRGBColorSpace
  return map
}

export function makeBook() {
  const book = new T.Group()
  const paper = new T.MeshStandardMaterial({ color: 0xefdfbf, roughness: 0.95 })
  const cover = new T.MeshStandardMaterial({ color: 0xad552e, roughness: 0.83 })
  const endpaper = new T.MeshStandardMaterial({ color: 0xd5c8ac })
  const page = new T.MeshStandardMaterial({ map: pageMap() })
  const top = new T.Mesh(new T.PlaneGeometry(1, 1, 128, 1), page)
  top.rotation.x = -Math.PI / 2
  top.receiveShadow = true
  book.add(top)
  function rect(material) {
    const block = new T.Mesh(new RoundedBoxGeometry(1, 1, 1, 2, 0.015), material)
    block.castShadow = block.receiveShadow = true
    book.add(block)
    return block
  }
  const backing = rect(cover)
  const pages = new T.Mesh(new T.BoxGeometry(1, 1, 1, 128, 1, 1), paper)
  pages.castShadow = pages.receiveShadow = true
  book.add(pages)
  const edges = Array.from({ length: 12 }, () => rect(endpaper))
  function size(w, h, d) {
    backing.scale.set(w, 2.2, d)
    backing.position.y = 1.1
    const bend = Math.min(5, h * 0.23)
    const bulk = h - bend - 2.2
    pages.scale.set(w - 6, 1, d - 6)
    pages.position.y = 2.2
    edges.forEach((edge, i) => {
      edge.position.y = 2.2 + (bulk * (i + 1)) / 13
      edge.scale.set(w - 5.5, 0.32, d - 5.5)
    })
    function rise(position) {
      const x = Math.abs(position * 2)
      return bend * (1 - Math.exp(-x * 19)) * (1 - x ** 4)
    }
    const edge = pages.geometry.attributes.position
    for (let i = 0; i < edge.count; i++) {
      edge.setY(i, edge.getY(i) > 0 ? bulk + rise(edge.getX(i)) : 0)
    }
    const pos = top.geometry.attributes.position
    for (let i = 0; i < pos.count; i++) pos.setZ(i, rise(pos.getX(i)))
    for (const { geometry } of [pages, top]) {
      geometry.attributes.position.needsUpdate = true
      geometry.computeVertexNormals()
      geometry.computeBoundingSphere()
    }
    top.scale.set(w - 6, d - 6, 1)
    top.position.y = h - bend + 0.05
  }
  return { book, size }
}
