import { hinges, shift } from './moves.js'

const rad = Math.PI / 180
const names = ['rail', 'joint', 'light', 'grip', 'splice', 'steel', 'active', 'key']
const channels = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16))
export function palette(colors) {
  const table = {}
  for (const name of names) {
    const rgb = channels(colors[name])
    table[name] = Uint32Array.from({ length: 256 }, (_, i) => {
      const [r, g, b] = rgb.map((c) =>
        Math.min(255, Math.round(c * (0.43 + (0.73 * i) / 255) + Math.max(0, i - 208) * 0.45)),
      )
      return (255 << 24) | (b << 16) | (g << 8) | r
    })
  }
  return table
}

// Read the untransformed, indexed meshes exported by model.py.
export function loadStand(bytes, { groups, matrices }) {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength)
  const size = view.getUint32(12, true)
  const model = JSON.parse(new TextDecoder().decode(bytes.subarray(20, 20 + size)))
  function unpack(i, type, width) {
    const a = model.accessors[i],
      b = model.bufferViews[a.bufferView]
    if (a.componentType !== (type === Float32Array ? 5126 : 5125) || b.byteStride)
      throw Error('Unexpected CAD format')
    return new type(
      bytes.buffer,
      bytes.byteOffset + 28 + size + (a.byteOffset || 0) + (b.byteOffset || 0),
      a.count * width,
    )
  }
  const meshes = []
  for (const node of model.nodes) {
    if (node.mesh === undefined || node.name.startsWith('phone_')) continue
    const primitive = model.meshes[node.mesh].primitives[0]
    const points = unpack(primitive.attributes.POSITION, Float32Array, 3).map((x) => x * 1000)
    const faces = unpack(primitive.indices, Uint32Array, 1)
    const group = groups[node.name]
    if (!group || node.matrix || node.rotation || node.translation) throw Error(node.name)
    const material = model.materials[primitive.material].name
    let hinge = null,
      index = 0
    if (node.name.endsWith('_screw')) {
      for (const [part, h] of Object.entries(hinges)) {
        if (Math.abs(points[2] - h.z) > h.size + 0.1) continue
        const xyz = [0, 1, 2].map((k) => Math.max(...points.filter((_, i) => i % 3 === k)))
        if (Math.abs(xyz[0] - h.x) > 0.01) continue
        hinge = part
        index = Math.abs(xyz[1] - h.size - h.y) < 0.1 ? 0 : 1
      }
    }
    meshes.push({ points, faces, group, material, hinge, index })
  }
  const stored = meshes.map((m) => {
    const transform = matrices[m.group]
    const points = new Float32Array(m.points.length)
    for (let i = 0; i < points.length; i += 3) {
      for (let j = 0; j < 3; j++) {
        const [a, b, c, t] = transform[j]
        points[i + j] = a * m.points[i] + b * m.points[i + 1] + c * m.points[i + 2] + t
      }
    }
    return { ...m, points }
  })
  return { meshes, stored }
}

export function jointTitle(s) {
  if (s.apart) return { Shelf: 'Shelf layout', Pack: 'Backpack layout', Fold: 'Folded frame' }[s.name]
  const part = s.part || 'arm'
  if (part === 'arm') return s.name === 'Fold' ? 'Arm hinge' : 'Height shoe'
  if (part === 'post' && s.name === 'Pack') return 'Upper socket'
  if (part === 'stem' || part === 'post') return 'Post socket'
  if (part.endsWith('wing')) return 'Rail joint'
  return s.name === 'Fold' ? 'Foot hinge' : 'Foot joint'
}

// The key is drawn at the socket size in the CAD file. Its long leg enters
// from the right, clear of the parts on either side of the hinge.
function allenKey(size) {
  const points = [],
    faces = []
  const r = (size === 5 ? 2.92 : 2.42) / Math.sqrt(3)
  for (const [x, y, angle] of [
    [0, 0, 0],
    [42, 0, 0],
    [44, 0.7, Math.PI / 4],
    [45, 2, Math.PI / 2],
    [45, 21, Math.PI / 2],
  ]) {
    const base = points.length / 3
    for (let i = 0; i < 6; i++) {
      const a = (i * Math.PI) / 3,
        side = r * Math.sin(a)
      points.push(x - side * Math.sin(angle), y + side * Math.cos(angle), r * Math.cos(a))
      const j = base + i,
        k = base + ((i + 1) % 6)
      if (base) faces.push(j - 6, j, k, k, k - 6, j - 6)
    }
  }
  for (let i = 1; i < 5; i++) faces.push(0, i, i + 1, 24, 25 + i, 24 + i)
  return { points, faces, material: 'key', group: 'tool' }
}
const keys = { 4: allenKey(4), 5: allenKey(5) }

// A small depth buffer keeps the replay independent of GPU availability.
function triangles(surface, v, faces, colors, shade) {
  const { width: w, height: h, depth, pixels } = surface
  for (let f = 0; f < faces.length; f += 3) {
    const a = faces[f] * 3,
      b = faces[f + 1] * 3,
      c = faces[f + 2] * 3
    const x = v[a],
      y = v[a + 1],
      z = v[a + 2]
    const dx = v[b] - x,
      dy = v[b + 1] - y,
      dz = v[b + 2] - z
    const ux = v[c] - x,
      uy = v[c + 1] - y,
      uz = v[c + 2] - z
    const nz = dx * uy - dy * ux
    if (nz >= -0.00001) continue
    const top = Math.max(0, Math.ceil(Math.min(y, v[b + 1], v[c + 1])))
    const bottom = Math.min(h - 1, Math.floor(Math.max(y, v[b + 1], v[c + 1])))
    if (bottom < top) continue
    const nx = dy * uz - dz * uy,
      ny = dz * ux - dx * uz
    const intensity = Math.max(
      0,
      Math.min(
        255,
        Math.round(
          111 -
            (138 * (nx * shade[0] + ny * shade[1] + nz * shade[2])) /
              Math.sqrt(nx * nx + ny * ny + nz * nz),
        ),
      ),
    )
    const color = colors[intensity]
    const zx = -nx / nz,
      zy = -ny / nz
    const s1 = dx / dy,
      s2 = ux / uy,
      s3 = (dx - ux) / (dy - uy)
    for (let row = top; row <= bottom; row++) {
      const py = row - y
      const ab = py * (py - dy) <= 0 && dy !== 0
      const ac = py * (py - uy) <= 0 && uy !== 0
      const bc = dx + (py - dy) * s3
      const start = ab ? py * s1 : bc
      const end = ac ? py * s2 : bc
      const lo = Math.max(0, Math.ceil(x + Math.min(start, end)))
      const hi = Math.min(w - 1, Math.floor(x + Math.max(start, end)))
      let d = z + zx * (lo - x) + zy * py
      for (let col = lo, i = row * w + lo; col <= hi; col++, i++, d += zx) {
        if (d > depth[i]) {
          pixels[i] = color
          depth[i] = d
        }
      }
    }
  }
}

function closeUp({ name, part }) {
  if (!part) part = 'arm'
  const sign = part.startsWith('Left') ? -1 : 1
  if (name === 'Fold') {
    const { x, y, z, pitch } = hinges[part]
    return [[x + 6, y + pitch / 2, z], 66, 14, 108]
  }
  if (part === 'arm') return [[70, 422, -260], 115, 13, 200]
  if (part === 'post' && name === 'Pack') return [[60, 222, -260], 44, 23, 235]
  if (part === 'post' || part === 'stem') return [[60, 105, -260], 44, 23, 246]
  if (part.endsWith('wing')) return [[116 * sign, 51, -260], sign * 24, 42, 167]
  return [[310 * sign, 57, -216], sign * 34, 40, 168]
}

function camera(az, el) {
  const a = az * rad,
    e = el * rad
  const ca = Math.cos(a),
    sa = Math.sin(a),
    ce = Math.cos(e),
    se = Math.sin(e)
  return [
    [ca, 0, -sa],
    [sa * se, -ce, ca * se],
    [sa * ce, se, ca * ce],
  ]
}
const dot = ([x, y, z], [a, b, c]) => x * a + y * b + z * c

export function createView(canvas, colors) {
  const ctx = canvas.getContext('2d')
  const { width, height } = canvas
  const data = ctx.createImageData(width, height)
  const pixels = new Uint32Array(data.data.buffer)
  const depth = new Float32Array(width * height)
  const surface = { width, height, pixels, depth }
  const paletteTable = palette(colors)
  const scratch = new Float64Array(24000)
  const [r, g, b] = channels(colors.shadow || '#21303b')
  const shade = Uint32Array.from({ length: 256 }, () => (38 << 24) | (b << 16) | (g << 8) | r)

  return function paint(modelData, state, detail = false) {
    const storage = detail && state.apart
    const close = detail && !storage && closeUp(state)
    const model = storage ? modelData.stored : modelData.meshes
    const [target, az, el, span] =
      close ||
      (storage
        ? [null, 27, 34, 0]
        : [null, state.name === 'Fold' ? 37 : 26, state.name === 'Fold' ? 20 : 27, 0])
    const axes = camera(az, el)
    const [right, down, front] = axes
    const light = axes.map((ax) => dot(ax, [-0.41, 0.83, 0.38]))
    const items = []
    let x0 = Infinity,
      x1 = -Infinity,
      y0 = Infinity,
      y1 = -Infinity
    for (const m of state.tool ? [...model, keys[hinges[state.part].size]] : model) {
      const { points: p, group } = m
      if (close && (Math.abs(p[0] - target[0]) > 410 || (group === 'arm' && state.part !== 'arm')))
        continue
      const screw = state.screws && state.part === m.hinge
      const pose = storage
        ? shift()
        : group === 'tool'
          ? state.tool
          : screw
            ? state.screws[m.index]
            : state.poses[group]
      const [tx, ty, tz, c, s] = pose
      const tint =
        group === state.part && m.material !== 'steel' && m.material !== 'grip' ? 'active' : m.material
      items.push([m, pose, paletteTable[tint]])
      if (close || group === 'tool') continue
      for (let i = 0; i < p.length; i += 3) {
        const x = p[i] + tx,
          y = p[i + 1] * c - p[i + 2] * s + ty,
          z = p[i + 1] * s + p[i + 2] * c + tz
        const u = x * right[0] + z * right[2],
          v = x * down[0] + y * down[1] + z * down[2]
        x0 = Math.min(x0, u)
        x1 = Math.max(x1, u)
        y0 = Math.min(y0, v)
        y1 = Math.max(y1, v)
      }
    }
    const scale = close ? height / span : 0.91 * Math.min(width / (x1 - x0), height / (y1 - y0))
    const ox = width / 2 - scale * (close ? dot(right, target) : (x0 + x1) / 2)
    const oy = height / 2 - scale * (close ? dot(down, target) : (y0 + y1) / 2)
    function screen(x, y, z) {
      return [
        ox + scale * (x * right[0] + z * right[2]),
        oy + scale * (x * down[0] + y * down[1] + z * down[2]),
      ]
    }
    pixels.fill(0)
    for (let pass = close ? 1 : 0; pass < 2; pass++) {
      depth.fill(-Infinity)
      for (const [mesh, [tx, ty, tz, c, s], colors] of items) {
        const p = mesh.points
        for (let i = 0; i < p.length; i += 3) {
          let x = p[i] + tx,
            y = p[i + 1] * c - p[i + 2] * s + ty,
            z = p[i + 1] * s + p[i + 2] * c + tz
          if (!pass) {
            x += 0.38 * y
            z -= 0.17 * y
            y = 0
          }
          scratch[i] = ox + scale * (x * right[0] + z * right[2])
          scratch[i + 1] = oy + scale * (x * down[0] + y * down[1] + z * down[2])
          scratch[i + 2] = scale * (x * front[0] + y * front[1] + z * front[2])
        }
        triangles(surface, scratch, mesh.faces, pass ? colors : shade, light)
      }
    }
    ctx.putImageData(data, 0, 0)
    if (!close) {
      ctx.save()
      const fade = ctx.createLinearGradient(0, 0, width, 0)
      for (const [n, alpha] of [
        [0, 0],
        [0.045, 1],
        [0.955, 1],
        [1, 0],
      ])
        fade.addColorStop(n, 'rgba(0,0,0,' + alpha + ')')
      ctx.globalCompositeOperation = 'destination-in'
      ctx.fillStyle = fade
      ctx.fillRect(0, 0, width, height)
      ctx.globalCompositeOperation = 'destination-over'
      ctx.strokeStyle = colors.grid
      ctx.lineWidth = width / 1650
      ctx.beginPath()
      for (let i = -800; i <= 800; i += 50) {
        ctx.moveTo(...screen(i, 0, -900))
        ctx.lineTo(...screen(i, 0, 900))
        ctx.moveTo(...screen(-900, 0, i))
        ctx.lineTo(...screen(900, 0, i))
      }
      ctx.stroke()
      ctx.restore()
    }
    return canvas
  }
}
