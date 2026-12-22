import * as T from 'three'
import { maple } from './finishes.js'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
import { group, mesh, box, cyl, knob, rod } from './model.js'

export const V = (...args) => new T.Vector3(...args)
export const pi = Math.PI
export const m = {}
export function prepare(materials) {
  const paint = (name, color, properties = {}) =>
    new T.MeshStandardMaterial({ name, color, roughness: 0.61, ...properties })
  Object.assign(m, materials, {
    enamel: paint('Porcelain enamel', 0xf5f5f2, { roughness: 0.28 }),
    stone: paint('Warm white counter', 0xfaf7ed, { roughness: 0.34 }),
    lacquer: paint('Painted fronts', 0xfaf8f0, { roughness: 0.44 }),
    shaded: paint('Painted fronts • indirect light', 0xf5f5f1, { vertexColors: true, roughness: 0.44 }),
    shell: paint('Cabinet case', 0xdad7cf),
    seam: paint('Joinery shadow', 0x716d64),
    interior: paint('Recess shadow', 0xafa999),
    steel: paint('Brushed steel', 0xbcc0c1, { metalness: 0.65, roughness: 0.31 }),
    chrome: paint('Polished nickel', 0xdeddd9, { metalness: 0.78, roughness: 0.19 }),
    glass: paint('Smoked glass', 0x1c2227, { metalness: 0.24, roughness: 0.15 }),
    rim: paint('Graphite', 0x4e5154, { metalness: 0.35 }),
    blue: paint('Display', 0x91dacc, { emissive: 0x579085 }),
    block: paint('Maple block', 0xffffff, { map: maple(), roughness: 0.48 }),
    blind: paint('Ivory slats', 0xf1ede2, { emissive: 0x28343b }),
    floor: materials.tile.clone(),
  })
  m.floor.color.setHex(0xf6e5c5)
  m.floor.name = 'Kitchen and laundry tile'
}
export const soft = (g, mat, x, y, z, w, h, d, r = 0.005) =>
  mesh(g, mat, new RoundedBoxGeometry(w, h, d, 1, r), x, y, z)

// Parts remain independent nodes in the GLB. Width follows the front face,
// depth runs back to the wall. Dimensions describe the body, excluding pulls.
export function part(parent, name, x, y, z, w, d, h, detail = '', angle = 0) {
  const g = group(parent, name, x, y, z, angle)
  g.userData = { part: name, width: w, depth: d, height: h, detail }
  return g
}
export function button(g, x, y, z, mat = m.iron, r = 0.016) {
  cyl(g, mat, x, y, z + 0.011, r * 0.47, 0.022).rotation.x = pi / 2
  knob(g, mat, x, y, z + 0.027, r).scale.z = 0.62
}
export function handle(g, x, y, z, len, vertical = false, mat = m.iron, r = 0.006) {
  const a = vertical ? 0 : len / 2,
    b = vertical ? len / 2 : 0
  const t = z + 0.031
  for (const side of [-1, 1]) {
    const p = V(x + a * side, y + b * side, t)
    rod(g, mat, V(p.x, p.y, z), p, r)
  }
  rod(g, mat, V(x - a, y - b, t), V(x + a, y + b, t), r * 1.12)
}
export function face(g, x, y, z, w, h, style = 'plain', side = 1) {
  // Narrow reveals, softly eased edges and bounced light at the bottom.
  const f = soft(g, m.shaded, x, y, z - 0.01, w - 0.0045, h - 0.005, 0.02, 0.0025)
  const p = f.geometry.attributes.position,
    c = []
  for (let i = 0; i < p.count; i++) {
    const l = (p.getY(i) < 0 ? 0.8 : 1.025) * (p.getZ(i) < 0 ? 0.78 : 1)
    c.push(l, l, l)
  }
  f.geometry.setAttribute('color', new T.Float32BufferAttribute(c, 3))
  if (style === 'drawer') handle(g, x, y + (h > 0.21 ? h / 2 - 0.068 : 0), z, Math.min(0.112, w - 0.07))
  if (style === 'bar')
    handle(g, x + side * (w / 2 - 0.046), y - h / 2 + Math.min(0.71, h * 0.24), z, 0.115, true)
  if (style === 'upper' || style === 'base')
    button(g, x + side * (w / 2 - 0.045), y + (h / 2 - 0.071) * (style === 'upper' ? -1 : 1), z)
  if (style === 'shaker') {
    const t = 0.047
    for (const s of [-1, 1]) {
      box(g, m.lacquer, x + (s * (w - t - 0.006)) / 2, y, z + 0.006, t, h - 0.006, 0.013)
      box(g, m.lacquer, x, y + (s * (h - t - 0.006)) / 2, z + 0.006, w - t * 2 - 0.006, t, 0.013)
    }
  }
}
export function carcass(g, w, h, d, toe = 0) {
  if (toe) box(g, m.interior, 0, toe / 2, (d - 0.087) / 2, w - 0.018, toe, d - 0.087)
  box(g, m.shell, 0, (h + toe) / 2, (d - 0.022) / 2, w - 0.002, h - toe, d - 0.022)
  box(g, m.seam, 0, (h + toe) / 2, d - 0.021, w - 0.007, h - toe - 0.006, 0.003)
}
export function cupboard(g, name, x, y, w, h, d, count = 2, style = 'upper') {
  const unit = part(g, name, x, y, 0, w, d, h)
  carcass(unit, w, h, d)
  for (let i = 0; i < count; i++)
    face(unit, ((i + 0.5) / count - 0.5) * w, h / 2, d, w / count, h, style, i % 2 ? -1 : 1)
  box(unit, m.panel, 0, 0.004, d / 2, w, 0.012, d)
  return unit
}
export function frame(g, mat, x, y, z, w, h, t, d) {
  for (const s of [-1, 1]) {
    box(g, mat, x + (s * (w - t)) / 2, y, z, t, h, d)
    box(g, mat, x, y + (s * (h - t)) / 2, z, w - t * 2, t, d)
  }
}
export function sash(parent, { center, width: w, sill, head }, blind = false) {
  const h = head - sill
  const g = part(
    parent,
    blind ? 'Laundry window' : 'Sink window',
    center,
    sill,
    0,
    w,
    0.125,
    h,
    'Sill ≈ ' + Math.round(sill * 100) + ' cm above floor',
  )
  box(g, m.sun, 0, h / 2, -0.11, w, h, 0.015)
  frame(g, m.trim, 0, h / 2, -0.045, w, h, 0.031, 0.119)
  frame(g, m.trim, 0, h / 2, 0.012, w + 0.083, h + 0.076, 0.052, 0.022)
  frame(g, m.panel, 0, h / 2, -0.064, w - 0.057, h - 0.057, 0.028, 0.041)
  box(g, m.trim, 0, h * 0.504, -0.038, w - 0.097, 0.041, 0.058)
  box(g, m.trim, 0, -0.009, -0.006, w + 0.145, 0.035, 0.203)
  box(g, m.trim, 0, -0.047, 0.014, w + 0.078, 0.045, 0.031)
  if (blind) {
    box(g, m.trim, 0, h - 0.04, 0.015, w - 0.022, 0.065, 0.046)
    for (let i = 0; i < 35; i++)
      box(g, m.blind, 0, 0.046 + (i * (h - 0.123)) / 35, 0.008, w - 0.052, 0.003, 0.036).rotation.x = 0.59
    for (let u of [-0.35, 0.35]) box(g, m.shell, u * w, h / 2, 0.024, 0.004, h - 0.08, 0.003)
    box(g, m.trim, 0, 0.043, 0.009, w - 0.051, 0.02, 0.042)
  } else {
    frame(g, m.trim, 0, h * 0.262, -0.028, w - 0.065, h * 0.476, 0.028, 0.044)
    box(g, m.steel, 0, h * 0.528, 0.001, 0.061, 0.017, 0.017)
  }
}
export function panelDoor(parent, offset, leaf, glazed) {
  const w = leaf.width - 0.014,
    h = 2.017
  const g = part(
    parent,
    glazed ? 'Glazed kitchen door' : 'Six-panel door',
    offset - leaf.start - leaf.width / 2,
    0.007,
    -0.034,
    w,
    0.04,
    h,
  )
  for (const sign of [-1, 1]) {
    box(g, m.trim, (sign * (w - 0.106)) / 2, h / 2, 0, 0.106, h, 0.039)
    for (const y of [0.24, 1, 1.8])
      if (sign === (glazed ? -1 : 1)) cyl(g, m.steel, (sign * w) / 2, y, 0.023, 0.006, 0.073)
  }
  const inner = w - 0.212
  box(g, m.trim, 0, 0.079, 0, inner, 0.158, 0.039)
  box(g, m.trim, 0, h - 0.052, 0, inner, 0.104, 0.039)
  if (glazed) {
    box(g, m.panel, 0, 0.518, -0.006, inner, 0.72, 0.023)
    box(g, m.trim, 0, 0.92, 0, inner, 0.115, 0.039)
    frame(g, m.trim, 0, 0.51, 0.01, inner, 0.704, 0.024, 0.024)
    for (let sign of [-1, 1]) {
      const bar = box(g, m.lacquer, 0, 0.51, 0.014, 0.078, Math.hypot(inner - 0.056, 0.65), 0.019)
      bar.rotation.z = sign * Math.atan2(inner - 0.056, 0.65)
    }
    const dh = h - 0.104 - 0.977
    box(g, m.sun, 0, 0.977 + dh / 2, -0.015, inner, dh, 0.009)
    frame(g, m.trim, 0, 0.977 + dh / 2, 0.003, inner, dh, 0.019, 0.035)
    for (let i = 1; i <= 2; i++) {
      box(g, m.trim, inner * (i / 3 - 0.5), 0.977 + dh / 2, 0.003, 0.02, dh, 0.03)
      box(g, m.trim, 0, 0.977 + (i * dh) / 3, 0.003, inner, 0.02, 0.03)
    }
  } else {
    box(g, m.trim, 0, 1, 0, inner, 1.83, 0.039)
    for (const side of [-1, 1])
      for (const [y, ch] of [
        [0.47, 0.54],
        [1.18, 0.69],
        [1.764, 0.222],
      ]) {
        const x = (side * inner) / 4,
          cw = inner / 2 - 0.053
        box(g, m.panel, x, y, 0.021, cw, ch, 0.004)
        frame(g, m.lacquer, x, y, 0.026, cw + 0.012, ch + 0.012, 0.014, 0.014)
        box(g, m.trim, x, y, 0.026, cw - 0.043, ch - 0.043, 0.008)
      }
  }
  const x = (glazed ? 1 : -1) * (w / 2 - 0.065),
    mat = glazed ? m.iron : m.chrome
  cyl(g, mat, x, 0.935, 0.023, 0.034, 0.012).rotation.x = pi / 2
  button(g, x, 0.935, 0.04, mat, 0.029)
}
