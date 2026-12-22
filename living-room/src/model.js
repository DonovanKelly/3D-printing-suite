import * as T from 'three'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { finishes, randomSequence } from './finishes.js'

// Metres. Origin at the fireplace corner, +X towards the window,
// +Z towards the carpeted room. Dimensions estimated from IMG_7235.
export const W = 5.76,
  D = 4.26,
  H = 2.46,
  wall = 0.125
export const door = { x: 1.22, width: 0.9, height: 2.035 }
export const windowBay = { x: W - 0.24 - 1.76, width: 1.76, sill: 0.815, head: 2.055 }
export const kitchen = { z: 1.45, width: 0.8 }
export const sideRoom = { x: W - 1.54 - 0.81, width: 0.81 }
export const hall = 0.9
export const bar = { width: 1.2, depth: 0.79 }
export const fire = { x: 0.69, z: 0.7 }
export const pendant = { x: 3.85, z: 0.91 }
const tile = 0.33,
  tileX = door.x + door.width + 0.055,
  tileZ = tile * 5 + 0.114
const PI = Math.PI,
  turn = PI * 2
const V = (x, y, z) => new T.Vector3(x, y, z)
let m
function group(parent, name, x = 0, y = 0, z = 0, angle = 0) {
  const g = new T.Group()
  g.name = name
  g.position.set(x, y, z)
  g.rotation.y = angle
  parent.add(g)
  return g
}
function mesh(g, mat, geo, x, y, z) {
  const obj = new T.Mesh(geo, mat)
  obj.position.set(x, y, z)
  obj.name = mat.name
  g.add(obj)
  return obj
}
function box(g, mat, x, y, z, w, h, d) {
  return mesh(g, mat, new T.BoxGeometry(w, h, d), x, y, z)
}
function cyl(g, mat, x, y, z, r, h, rt = r, n = 48) {
  return mesh(g, mat, new T.CylinderGeometry(rt, r, h, n), x, y, z)
}
function ring(g, mat, x, y, z, r, t) {
  const o = mesh(g, mat, new T.TorusGeometry(r, t, 8, 64), x, y, z)
  o.rotation.x = PI / 2
  return o
}
function rod(g, mat, a, b, r, n = 10) {
  const mid = a.clone().lerp(b, 0.5)
  const obj = cyl(g, mat, mid.x, mid.y, mid.z, r, a.distanceTo(b), r, n)
  obj.quaternion.setFromUnitVectors(V(0, 1, 0), b.clone().sub(a).normalize())
  return obj
}
function knob(g, mat, x, y, z, r) {
  return mesh(g, mat, new T.SphereGeometry(r, 14, 10), x, y, z)
}
function spindle(g, mat, profile, start = 0, sweep = turn) {
  const points = profile.map(([r, h]) => new T.Vector2(r, h))
  return mesh(g, mat, new T.LatheGeometry(points, Math.ceil((88 * sweep) / turn), start, sweep), 0, 0, 0)
}
function prism(g, mat, points, base, height, bevel = 0.0015) {
  const shape = new T.Shape(points.map(([x, z]) => new T.Vector2(x, -z)))
  const geo = new T.ExtrudeGeometry(shape, {
    depth: height,
    bevelEnabled: bevel > 0,
    bevelSegments: 1,
    bevelSize: bevel,
    bevelThickness: bevel,
  })
  const p = mesh(g, mat, geo, 0, base, 0)
  p.rotation.x = -PI / 2
  return p
}

// Subdivided finish surfaces carry soft light and contact shadows. Only
// exposed faces need this extra geometry. Coordinates are local to the wall.
const exp = Math.exp,
  sq = (x) => x * x,
  clamp = (x, min, max) => Math.max(min, Math.min(max, x))
function paintedFace(g, mat, w, h, x, y, z, shade, angle = 0, uv = null) {
  const geom = new T.PlaneGeometry(w, h, Math.ceil(w / 0.033), Math.ceil(h / 0.033))
  const { position, uv: tex } = geom.attributes,
    colors = []
  for (let i = 0; i < position.count; i++) {
    const u = position.getX(i) + x,
      v = position.getY(i) + (angle > 0 ? z : angle < 0 ? -z : y)
    colors.push(...shade(u, angle < 0 ? -v : v))
    if (uv) tex.setXY(i, ...uv(u, -v))
  }
  geom.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
  mat.vertexColors = true
  const p = mesh(g, mat, geom, x, y, z)
  p.rotation.x = angle
  return p
}

const cans = [
  [0.97, 1.02],
  [2.64, 0.79],
  [4.98, 0.7],
  [0.8, D - 0.76],
  [2.69, D - 0.78],
  [W - 1.18, D - 0.66],
]
function floorLight(x, z) {
  const dx = Math.min(x, W - x),
    dz = Math.min(z, D - z)
  const sx = Math.max(0, W - bar.depth - x),
    sz = Math.max(0, D - bar.width - z)
  const fp = Math.hypot(x - fire.x, z - fire.z)
  const edge = (a) => 0.14 * exp(-Math.max(a, 0) * 4.8) + 0.24 * exp(-Math.max(a, 0) * 34)
  const hearth = Math.max(0, Math.hypot(Math.max(x - 0.55, 0), Math.max(z - 0.57, 0)) - 0.68)
  const shadow =
    1 -
    edge(dx) -
    edge(dz) -
    0.92 * edge(Math.hypot(sx, sz)) -
    0.95 * edge(hearth) -
    0.42 * exp(-sq(fp / 0.76)) -
    0.13 * exp(-sq((x - 1.2) / 0.79) - sq((z - 1.15) / 0.7))
  const day =
    0.37 * exp(-sq((x - 4.5) / 1.27) - sq((z - 0.37) / 1.86)) +
    0.23 * exp(-sq((x - 1.85) / 0.72) - sq(z / 1.8))
  const soft = 0.77 + 0.095 * exp(-sq(x - 3) - sq(z - 2))
  const c = Math.max(0.24, shadow)
  return [c * (soft + day * 0.83), c * (soft + day * 0.98), c * (soft + day * 1.33)]
}
function flooring(root) {
  const g = group(root, 'Floor')
  box(g, m.plinth, W / 2, -0.089, D / 2, W + 2 * wall, 0.172, D + 2 * wall)
  box(g, m.edge, W / 2, -0.006, D / 2, W + 2 * wall, 0.01, D + 2 * wall)
  // Matching UV coordinates across the two sides of the tile notch.
  for (const [x, z, w, d] of [
    [tileX, 0, W - tileX, tileZ],
    [0, tileZ, W, D - tileZ],
  ]) {
    paintedFace(g, m.floor, w, d, x + w / 2, 0, z + d / 2, floorLight, -PI / 2, (u, v) => [u / W, 1 - v / D])
  }
  box(g, m.grout, tileX / 2, -0.001, tileZ / 2, tileX, 0.004, tileZ)
  for (let x = tileX; x > 0.001; x -= tile)
    for (let z = tileZ; z > 0.001; z -= tile) {
      const w = Math.min(x, tile) - 0.004,
        d = Math.min(z, tile) - 0.004
      const cx = x - w / 2 - 0.002,
        cz = z - d / 2 - 0.002
      paintedFace(g, m.tile, w, d, cx, 0.003, cz, floorLight, -PI / 2)
    }
  box(g, m.bronze, tileX, 0.003, tileZ / 2, 0.018, 0.009, tileZ + 0.01)
  box(g, m.bronze, tileX / 2, 0.003, tileZ, tileX, 0.009, 0.018)
}

function wallLight(u, y, L, id, openings) {
  let distance = Math.min(u, L - u)
  const upper = H - y
  let shadow =
    0.095 * exp(-5 * distance) + 0.19 * exp(-18 * distance) + 0.18 * exp(-8 * y) + 0.12 * exp(-5 * upper)
  shadow += 0.19 * exp(-50 * Math.max(0, y - 0.076)) + 0.1 * exp(-44 * Math.max(0, upper - 0.057))
  let sun = 0
  for (const [a, b, sill, head] of openings) {
    const dx = Math.max(a - u, 0, u - b),
      dy = Math.max(y - head, 0, sill - y)
    const rim = Math.max(0, Math.hypot(dx, dy) - 0.05)
    shadow += 0.18 * exp(-48 * rim) + 0.05 * exp(-8 * rim)
    sun += (id === 0 ? 0.2 : 0.07) * exp(-2.7 * rim)
    if (sill > 0 && y < sill) shadow += 0.19 * exp(-10 * dy - 18 * dx)
  }
  if (id === 0 || id === 3) {
    const a = id === 0 ? u : L - u
    shadow += 0.185 * exp(-sq((a - 0.68) / 0.45)) + 0.14 * exp(-sq((a - 0.68) / 0.9) - sq((y - 0.59) / 0.61))
  }
  if (id === 1 || id === 2) {
    const d = id === 1 ? D - bar.width - u : u - bar.depth
    shadow += 0.23 * exp(-Math.abs(d) * 9)
  }
  let wash = 0
  if (id >= 0)
    for (const [x, z] of cans) {
      const t = [u - x, u - z, W - u - x, D - u - z][id]
      const lateral = [z, W - x, D - z, x][id]
      wash += 0.285 * exp(-sq(t / (0.42 + 0.3 * upper)) - sq((upper - 1.03) / 0.99) - sq(lateral / 1.53))
    }
  const l = Math.max(0.35, 1 - shadow * 1.13)
  return [
    l * (0.843 + wash + sun * 0.87),
    l * (0.84 + wash * 0.94 + sun),
    l * (0.819 + wash * 0.86 + sun * 1.19),
  ]
}

// Each wall has a solid shell, through-openings, jambs and a separate
// cutaway profile. Local +Z always faces into the room.
function makeWall(root, id, title, x, z, angle, L, openings, ends = null) {
  const g = group(root, title, x, 0, z, angle)
  const low = group(root, title + ' • cut', x, 0, z, angle)
  const finish = m.wall.clone()
  const [a, b] = ends || (id % 2 ? [0, L] : [-wall, L + wall])
  const shade = (u, y) => wallLight(u, y, L, ends ? -1 : id, openings)
  function segment(l, r, lo, hi) {
    if (r - l < 0.0001 || hi - lo < 0.0001) return
    const mid = (l + r) / 2,
      y = (lo + hi) / 2
    box(g, m.wall, mid, y, -wall / 2 - 0.001, r - l, hi - lo, wall - 0.002)
    const start = Math.max(l, 0),
      end = Math.min(L, r)
    if (end > start) paintedFace(g, finish, end - start + 0.00015, hi - lo, (start + end) / 2, y, 0, shade)
    if (lo === 0) {
      box(low, m.cap, mid, 0.064, -wall / 2, r - l, 0.128, wall)
      for (const o of [low, g]) {
        const w = end - start,
          u = (start + end) / 2
        if (w <= 0) continue
        box(o, m.trim, u, 0.033, 0.008, w, 0.066, 0.016)
        box(o, m.trim, u, 0.068, 0.006, w, 0.009, 0.012)
        box(o, m.edge, u, 0.008, 0.019, w, 0.016, 0.012)
      }
    }
  }
  let current = a
  for (const [l, r, s, h] of openings) {
    segment(current, l, 0, H)
    segment(l, r, 0, s)
    segment(l, r, h, H)
    current = r
    if (!s) {
      for (const dir of [-1, 1]) {
        const u = dir < 0 ? l : r
        box(g, m.trim, u - 0.001 * dir, h / 2, -wall / 2, 0.011, h, wall + 0.005)
        box(g, m.trim, u + dir * 0.027, h / 2, 0.011, 0.058, h, 0.022)
        box(g, m.trim, u + dir * 0.05, h / 2, 0.023, 0.009, h, 0.006)
        box(g, m.reveal, u - dir * 0.009, h / 2, -0.065, 0.013, h, 0.025)
        box(low, m.trim, u + dir * 0.028, 0.065, 0.011, 0.057, 0.13, 0.021)
      }
      box(g, m.trim, (l + r) / 2, h + 0.027, 0.011, r - l + 0.112, 0.054, 0.022)
      box(g, m.trim, (l + r) / 2, h, -wall / 2, r - l, 0.012, wall)
      for (const obj of [low, g])
        box(obj, id === 3 ? m.plinth : m.bronze, (l + r) / 2, 0.001, -wall / 2, r - l, 0.007, wall)
    }
  }
  segment(current, b, 0, H)
  box(g, m.cap, (b + a) / 2, H + 0.002, -wall / 2, b - a, 0.004, wall)
  for (const [h, d, offset] of [
    [0.013, 0.016, 0.051],
    [0.031, 0.026, 0.032],
    [0.018, 0.04, 0.009],
  ]) {
    box(g, m.trim, L / 2, H - offset, d * 0.5, L, h, d)
  }
  return { g, low }
}

function switchPlate(g, x, y, w = 0.072, outlet = false) {
  box(g, m.trim, x, y, 0.007, w, 0.113, 0.014)
  if (outlet) {
    for (let h of [y - 0.023, y + 0.023]) {
      cyl(g, m.panel, x, h, 0.016, 0.019, 0.005).rotation.x = PI / 2
      for (let j of [-1, 1]) box(g, m.iron, x + j * 0.006, h, 0.02, 0.002, 0.009, 0.002)
    }
  } else {
    for (let shift of w > 0.1 ? [-0.024, 0.024] : [0]) {
      box(g, m.panel, x + shift, y, 0.015, 0.027, 0.059, 0.008)
      box(g, m.trim, x + shift, y, 0.02, 0.021, 0.045, 0.007).rotation.x = -0.16
    }
  }
}

function windowUnit(parent) {
  const { x, width: w, sill: s, head: h } = windowBay
  const c = x + w / 2,
    height = h - s
  const g = group(parent, 'Dining window and Venetian blinds', c, s, 0)
  box(g, m.sun, 0, height / 2, -0.111, w, height, 0.014)
  for (let i of [-1, 1]) {
    box(g, m.trim, i * (w / 2 - 0.014), height / 2, -0.048, 0.033, height, 0.139)
    box(g, m.trim, i * (w / 2 + 0.023), height / 2, 0.008, 0.047, height, 0.017)
    box(g, m.trim, 0, i === 1 ? height : 0, -0.05, w, 0.049, 0.133)
  }
  box(g, m.trim, 0, height / 2, -0.082, 0.042, height, 0.046)
  box(g, m.trim, 0, -0.005, -0.013, w + 0.152, 0.032, 0.199)
  box(g, m.trim, 0, -0.044, 0.013, w + 0.073, 0.049, 0.026)
  box(g, m.trim, 0, height - 0.024, 0.008, w + 0.066, 0.079, 0.084)
  for (let i = 0; i < 26; i++) {
    const slat = box(g, m.slat, 0, 0.085 + (i * (height - 0.165)) / 25, -0.007, w - 0.043, 0.0036, 0.054)
    const p = slat.geometry.attributes.position
    const colors = []
    for (let j = 0; j < p.count; j++) {
      const k = p.getZ(j) < 0 ? 0.46 : 1
      colors.push(k, k, k)
    }
    slat.geometry.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
    slat.rotation.x = 0.8
  }
  for (const offset of [-0.445, -0.16, 0.16, 0.445]) {
    box(g, m.trim, offset * w, height / 2, 0.012, 0.006, height - 0.12, 0.004)
  }
  box(g, m.trim, 0, 0.057, -0.009, w - 0.045, 0.023, 0.055)
}

function entry(parent) {
  const { x, width: w, height: h } = door
  const g = group(parent, 'Nine-light exterior door', x + w / 2, 0, -0.018)
  const glassW = w - 0.212,
    low = 0.952,
    high = h - 0.145
  // Stiles and rails surround an actual opening.
  for (const side of [-1, 1]) {
    box(g, m.oak, side * (w / 2 - 0.055), h / 2, -0.025, 0.106, h - 0.008, 0.049)
    box(g, m.edge, (side * glassW) / 2, (low + high) / 2, -0.008, 0.016, high - low, 0.024)
  }
  box(g, m.oak, 0, (h + high) / 2, -0.025, glassW, h - high - 0.002, 0.049)
  box(g, m.oak, 0, low - 0.077, -0.025, glassW, 0.154, 0.049)
  box(g, m.oak, 0, 0.069, -0.025, glassW, 0.135, 0.049)
  box(g, m.stain, 0, 0.466, -0.038, glassW, 0.66, 0.026)
  for (const side of [-1, 1]) {
    const brace = box(g, m.oak, 0, 0.466, -0.011, 0.838, 0.097, 0.029)
    brace.rotation.z = side * 0.766
    if (side === 1) brace.position.z += 0.001
  }
  box(g, m.sun, 0, (low + high) / 2, -0.027, glassW, high - low, 0.011)
  for (let j = 1; j < 3; j++) {
    box(g, m.oak, (j / 3 - 0.5) * glassW, (low + high) / 2, -0.012, 0.023, high - low, 0.03)
    box(g, m.oak, 0, low + (j * (high - low)) / 3, -0.012, glassW, 0.027, 0.029)
  }
  for (const y of [0.2, 1.0, 1.84]) cyl(g, m.bronze, -w / 2 + 0.007, y, 0.006, 0.009, 0.105)
  for (const y of [0.908, 1.043]) {
    cyl(g, m.bronze, w / 2 - 0.071, y, 0.011, 0.038, 0.021).rotation.x = PI / 2
    cyl(g, m.iron, w / 2 - 0.071, y, 0.031, 0.016, 0.034).rotation.x = PI / 2
  }
  rod(g, m.bronze, V(0.38, 0.908, 0.048), V(0.269, 0.923, 0.062), 0.012)
  // White flap mounted on the bottom panel.
  box(g, m.panel, 0, 0.335, 0.02, 0.286, 0.417, 0.056)
  box(g, m.trim, 0, 0.335, 0.052, 0.282, 0.407, 0.015)
  box(g, m.panel, 0, 0.335, 0.061, 0.241, 0.365, 0.008)
  box(g, m.trim, 0, 0.335, 0.068, 0.231, 0.353, 0.007)
  box(g, m.reveal, 0, 0.465, 0.073, 0.041, 0.009, 0.012)
  box(g, m.trim, 0, 0.474, 0.082, 0.048, 0.012, 0.02)
}

function cabinets(root) {
  // The counter projects farther into the room than the bookcase.
  const w = bar.width
  const g = group(root, 'Built-in counter', W, 0, D - w / 2, -PI / 2)
  const top = group(root, 'Open shelves', W, 0, D - w / 2, -PI / 2)
  const depth = bar.depth
  box(g, m.trim, 0, 0.455, 0.088, w - 0.01, 0.91, 0.176)
  box(g, m.reveal, 0, 0.058, (depth - 0.105) / 2, w - 0.038, 0.116, depth - 0.105)
  box(g, m.panel, 0, 0.49, (depth - 0.058) / 2, w - 0.006, 0.78, depth - 0.058)
  box(g, m.trim, 0, 0.893, depth / 2, w + 0.009, 0.043, depth)
  box(g, m.reveal, 0, 0.868, depth / 2 - 0.015, w - 0.005, 0.016, depth - 0.03)
  const z = depth - 0.047
  function front(u, y, width, height) {
    box(g, m.trim, u, y, z, width - 0.005, height - 0.005, 0.022)
    box(g, m.panel, u, y, z + 0.011, width - 0.075, height - 0.075, 0.003)
    box(g, m.trim, u, y, z + 0.013, width - 0.086, height - 0.086, 0.004)
  }
  for (const dir of [-1, 1]) {
    const center = -w * 0.155
    front(center + w * 0.17 * dir, 0.493, w * 0.34, 0.741)
    const x = center + dir * 0.047
    cyl(g, m.iron, x, 0.805, z + 0.024, 0.008, 0.027).rotation.x = PI / 2
    knob(g, m.iron, x, 0.805, z + 0.043, 0.017)
  }
  for (let i = 0; i < 4; i++) {
    const y = 0.214 + 0.185 * i,
      u = w * 0.34
    front(u, y, w * 0.307, 0.185)
    for (const d of [-0.05, 0.05]) box(g, m.iron, u + d, y + 0.016, z + 0.025, 0.011, 0.011, 0.026)
    box(g, m.iron, u, y + 0.016, z + 0.041, 0.112, 0.013, 0.013)
  }
  const a = 1.375,
    b = 2.14
  box(top, m.trim, 0, (a + 0.91) / 2, 0.09, w, a - 0.91, 0.18)
  paintedFace(top, m.panel.clone(), w, a - 0.91, 0, (a + 0.91) / 2, 0.181, (u, y) => {
    const t =
      0.94 -
      0.48 * exp(-7 * Math.max(0, a - y)) -
      0.12 * exp(-18 * (w / 2 - Math.abs(u))) -
      0.11 * exp(-29 * (y - 0.91))
    return [t, t, t * 0.98]
  })
  box(top, m.trim, 0, (H + b) / 2, 0.232, w, H - b, 0.464)
  box(top, m.trim, 0, b + 0.031, 0.467, w, 0.064, 0.017)
  box(top, m.trim, 0, (a + b) / 2, 0.103, w, b - a, 0.206)
  for (let i of [-1, 1]) box(top, m.trim, i * (w / 2 - 0.026), (b + a) / 2, 0.328, 0.052, b - a, 0.269)
  for (const y of [a, 1.671, 1.934, b]) box(top, m.trim, 0, y, 0.329, w, 0.023, 0.274)
  box(top, m.trim, 0, H - 0.023, 0.48, w, 0.047, 0.036)
  for (const [lo, hi] of [
    [a, 1.671],
    [1.671, 1.934],
    [1.934, b],
  ]) {
    paintedFace(top, m.panel.clone(), w - 0.105, hi - lo, 0, (lo + hi) / 2, 0.207, (u, y) => {
      const c =
        0.76 -
        0.26 * exp(-20 * Math.min(y - lo, hi - y, w / 2 - 0.05 - Math.abs(u))) -
        (0.16 * (y - lo)) / (hi - lo)
      return [c, c * 0.96, c * 0.92]
    })
  }
  return top
}

function hearth(root) {
  const g = group(root, 'Raised brick hearth')
  const rand = randomSequence(274)
  const clay = () => m.bricks[Math.floor(rand() * m.bricks.length)]
  // Curved soldier course around the body of the hearth and short return
  // along the wall beside the hall.
  const cx = 0.525,
    cz = 0.585,
    R = 0.638,
    X = cx + R,
    Z = cz + R
  const arc = (a, r) => [cx + Math.cos(a) * r, cz + Math.sin(a) * r]
  const boundary = [
    [0, 0],
    [X, 0],
    ...Array.from({ length: 29 }, (_, i) => arc(((PI / 2) * i) / 28, R)),
    [0.385, Z],
    [0.385, tileZ],
    [0, tileZ],
  ]
  prism(g, m.mortar, boundary, 0.003, 0.082, 0)
  function brick(x, z, w, d) {
    box(g, clay(), x, 0.054, z, w - 0.01, 0.097 + rand() * 0.004, d - 0.01)
  }
  for (let i = 0; i < 6; i++) brick(X - 0.102, ((i + 0.5) * cz) / 6, 0.204, cz / 6)
  for (let i = 0; i < 12; i++) {
    const step = PI / 24,
      a = i * step + 0.01,
      b = (i + 1) * step - 0.01
    prism(
      g,
      clay(),
      [arc(a, R), arc(b, R), arc(b, R - 0.207), arc(a, R - 0.207)],
      0.006,
      0.094 + rand() * 0.004,
    )
  }
  for (let i = 0; i < 5; i++) brick(((i + 0.5) * cx) / 5, Z - 0.103, cx / 5, 0.206)
  for (let i = 0; i < 4; i++)
    for (let j = 0; j < 3; j++)
      brick((i + 0.5) * 0.096, Z + ((j + 0.5) * (tileZ - Z)) / 3, 0.096, (tileZ - Z) / 3)
  // Running bond in the field inside the curved border.
  for (let j = 0; j < 10; j++) {
    const z = ((j + 0.5) * (Z - 0.21)) / 10
    const hi = cx + Math.sqrt(Math.max(0, sq(R - 0.213) - sq(Math.max(z - cz + 0.05, 0))))
    let left = 0
    while (left < hi - 0.01) {
      const len = Math.min(left === 0 && j % 2 ? 0.106 : 0.215, hi - left)
      if (len > 0.011) brick(left + len / 2, z, len, (Z - 0.21) / 10)
      left += len
    }
  }
  // Darken the masonry under the pedestal and at the two wall edges.
  for (const part of g.children) {
    const { position: p } = part.geometry.attributes
    const colors = []
    part.updateMatrix()
    for (let i = 0; i < p.count; i++) {
      const { x, y, z } = V().fromBufferAttribute(p, i).applyMatrix4(part.matrix)
      const dist = Math.hypot(x - fire.x, z - fire.z)
      const k =
        0.94 -
        0.66 * exp(-sq(dist / 0.55)) -
        0.2 * exp(-sq((dist - 0.23) / 0.13)) -
        0.25 * exp(-Math.min(x, z) * 7)
      const t = Math.max(0.19, k) * (y < 0.09 ? 0.69 : 0.95)
      colors.push(t, t, t)
    }
    part.material.vertexColors = true
    part.geometry.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
  }
  box(g, m.edge, X / 2, 0.082, 0.029, X, 0.152, 0.058)
  box(g, m.edge, 0.029, 0.082, tileZ / 2, 0.058, 0.152, tileZ)
  return g
}

function fireplace(root) {
  const g = group(root, 'Conical fireplace', fire.x, 0, fire.z, PI * 0.25)
  spindle(g, m.stove, [
    [0, 0.101],
    [0.225, 0.101],
    [0.242, 0.105],
    [0.245, 0.117],
    [0.239, 0.13],
    [0.213, 0.15],
    [0.169, 0.162],
    [0.129, 0.181],
    [0.105, 0.206],
    [0.094, 0.241],
    [0.094, 0.293],
    [0.11, 0.328],
    [0.14, 0.35],
    [0.24, 0.378],
    [0.355, 0.389],
    [0.416, 0.401],
    [0.393, 0.465],
    [0.374, 0.464],
    [0.365, 0.425],
    [0, 0.419],
  ])
  cyl(g, m.ash, 0, 0.45, 0, 0.379, 0.027)
  ring(g, m.flue, 0, 0.463, 0, 0.386, 0.007)
  // Two shells give the hood a dark interior. The opening wraps around
  // the front of the cone, tapering to a curved lintel under the pipe.
  const cut = 1.52,
    r0 = 0.392,
    r1 = 0.102,
    y0 = 0.462,
    y1 = 1.102
  const radius = (y) => r0 + ((r1 - r0) * (y - y0)) / (y1 - y0)
  const hood = (a, h, inset = 0) => V(Math.sin(a) * (radius(h) - inset), h, Math.cos(a) * (radius(h) - inset))
  for (const inside of [false, true]) {
    const inset = inside ? 0.009 : 0
    const wall = [
      [r0 - inset, y0],
      [r1 - inset, y1],
    ]
    spindle(g, inside ? m.firebox : m.stove, inside ? wall.reverse() : wall, cut, turn - 2 * cut)
  }
  // Shape the rolled arch on the actual cone surface.
  const arch = []
  for (let j = 0; j <= 56; j++) {
    const t = j / 28 - 1,
      a = t * cut
    const y = 0.58 + 0.18 * Math.sqrt(1 - t * t)
    arch.push({ a, y })
  }
  function strip(mat, first, second) {
    const xyz = [],
      index = []
    arch.forEach(({ a, y }, i) => {
      xyz.push(...first(a, y).toArray(), ...second(a, y).toArray())
      const k = i * 2
      if (i) index.push(k - 2, k, k - 1, k - 1, k, k + 1)
    })
    const shape = new T.BufferGeometry()
    shape.setIndex(index)
    shape.setAttribute('position', new T.Float32BufferAttribute(xyz, 3))
    shape.setAttribute('uv', new T.Float32BufferAttribute(new Float32Array((xyz.length / 3) * 2), 2))
    shape.computeVertexNormals()
    mesh(g, mat, shape, 0, 0, 0)
  }
  strip(
    m.stove,
    (a, y) => hood(a, y),
    (a) => hood(a, y1),
  )
  strip(
    m.firebox,
    (a) => hood(a, y1, 0.009),
    (a, y) => hood(a, y, 0.009),
  )
  strip(
    m.firebox,
    (a, y) => hood(a, y, 0.009),
    (a, y) => hood(a, y),
  )
  for (let sign of [-1, 1]) rod(g, m.flue, hood(sign * cut, y0), hood(sign * cut, 0.58), 0.005)
  for (let i = -3; i <= 3; i++) {
    const x = i * 0.064
    rod(g, m.iron, V(x, 0.511, -0.122), V(x, 0.511, 0.155), 0.009)
    rod(g, m.iron, V(x, 0.511, -0.122), V(x, 0.579, -0.155), 0.009)
    rod(g, m.iron, V(x, 0.511, 0.155), V(x, 0.557, 0.18), 0.009)
  }
  for (let x of [-0.144, 0.144]) {
    rod(g, m.iron, V(x, 0.498, -0.166), V(x, 0.498, 0.188), 0.012)
    for (let z of [-0.126, 0.136]) cyl(g, m.iron, x, 0.481, z, 0.011, 0.049)
  }
  const pipe = group(root, 'Stovepipe', fire.x, 0, fire.z)
  cyl(pipe, m.stove, 0, (H + 1.095) / 2, 0, 0.097, H - 1.095)
  for (const h of [1.104, 1.17, 1.22, 1.865, 1.92, H - 0.18]) {
    cyl(pipe, m.flue, 0, h, 0, 0.101, 0.012)
    ring(pipe, m.stove, 0, h + 0.006, 0, 0.1, 0.003)
  }
  cyl(pipe, m.flue, 0, H - 0.01, 0, 0.193, 0.021)
  cyl(pipe, m.iron, 0, H - 0.023, 0, 0.112, 0.012)
  rod(pipe, m.iron, V(-0.093, 1.14, 0), V(-0.158, 1.14, 0), 0.006)
  rod(pipe, m.bronze, V(-0.158, 1.14, 0), V(-0.18, 1.21, 0), 0.009)
  return pipe
}

function lighting(root) {
  const ceiling = group(root, 'Ceiling and downlights')
  box(ceiling, m.wall, W / 2, H + 0.052, D / 2, W + wall * 2, 0.1, D + 2 * wall)
  paintedFace(
    ceiling,
    m.wall.clone(),
    W,
    D,
    W / 2,
    H,
    D / 2,
    (x, z) => {
      let t = 1.08 - 0.26 * exp(-Math.min(x, W - x, z, D - z) * 8)
      for (const [a, b] of cans) t += 0.16 * exp(-sq((x - a) / 0.36) - sq((z - b) / 0.36))
      return [t, t, t]
    },
    Math.PI / 2,
  )
  for (const [x, z] of cans) {
    cyl(ceiling, m.trim, x, H - 0.004, z, 0.093, 0.009)
    cyl(ceiling, m.white, x, H - 0.009, z, 0.077, 0.003)
  }
  const g = group(root, 'Woven pendant', pendant.x, 0, pendant.z)
  const base = 1.53,
    height = 0.465
  cyl(g, m.iron, 0, H - 0.014, 0, 0.071, 0.028)
  cyl(g, m.iron, 0, (H + base + height) / 2, 0, 0.005, H - base - height)
  cyl(g, m.bronze, 0, base + height - 0.026, 0, 0.027, 0.079)
  knob(g, m.bulb, 0, base + 0.149, 0, 0.056)
  cyl(g, m.trim, 0, base + 0.29, 0, 0.011, 0.219)
  const profile = (t) => 0.228 * Math.sqrt(1 - sq(t * 0.995))
  for (let i = 0; i < 53; i++) {
    const t = i / 53,
      next = (i + 0.82) / 53
    spindle(g, m.wicker, [
      [profile(t), base + t * height],
      [profile(next), base + next * height],
    ])
  }
  ring(g, m.warp, 0, base, 0, 0.228, 0.0055)
  for (let i = 0; i < 40; i++) {
    const a = (turn * i) / 40
    const path = new T.CatmullRomCurve3(
      Array.from({ length: 13 }, (_, j) => {
        const t = Math.sin(((j / 12) * PI) / 2),
          r = profile(t) + 0.0006
        return V(Math.cos(a) * r, base + t * height, Math.sin(a) * r)
      }),
    )
    mesh(g, m.warp, new T.TubeGeometry(path, 16, 0.0026, 4), 0, 0, 0)
  }
  return { ceiling, pendant: g }
}

// Batch repeated small pieces per assembly so that the entire room can
// be orbited on a phone while retaining editable, named groups in glTF.
function batch(g) {
  const sets = new Map()
  for (const obj of [...g.children]) {
    if (obj.isGroup) {
      batch(obj)
      continue
    }
    const key = obj.material.uuid + (obj.geometry.index ? 'I' : 'N')
    if (!sets.has(key)) sets.set(key, [])
    sets.get(key).push(obj)
  }
  for (const pieces of sets.values()) {
    if (pieces.length === 1) continue
    const geometries = pieces.map((o) => {
      o.updateMatrix()
      g.remove(o)
      return o.geometry.applyMatrix4(o.matrix)
    })
    mesh(g, pieces[0].material, mergeGeometries(geometries), 0, 0, 0)
    geometries.forEach((geo) => geo.dispose())
  }
}

export function buildRoom() {
  m = finishes()
  const root = new T.Group()
  root.name = 'Dining room'
  flooring(root)
  const { x, width, sill, head } = windowBay
  const walls = [
    makeWall(root, 0, 'Exterior wall', 0, 0, 0, W, [
      [door.x, door.x + door.width, 0, door.height],
      [x, x + width, sill, head],
    ]),
    makeWall(root, 1, 'Kitchen wall', W, 0, -PI / 2, D, [[kitchen.z, kitchen.z + kitchen.width, 0, 2.03]]),
    makeWall(root, 2, 'Interior wall', W, D, PI, W, [
      [W - sideRoom.x - sideRoom.width, W - sideRoom.x, 0, 2.03],
    ]),
    makeWall(root, 3, 'Hall wall', 0, D, PI / 2, D, [[0, hall, 0, 2.08]]),
  ]
  const exterior = walls[0].g
  entry(exterior)
  windowUnit(exterior)
  switchPlate(exterior, door.x + door.width + 0.13, 1.32)
  switchPlate(exterior, 2.61, 0.29, 0.072, true)
  switchPlate(exterior, x + width / 2, 0.29, 0.072, true)
  switchPlate(walls[1].g, kitchen.z + kitchen.width + 0.153, 1.25, 0.117)
  const upper = cabinets(root)
  hearth(root)
  const pipe = fireplace(root)
  const { ceiling, pendant } = lighting(root)
  batch(root)
  function show(mode, camera) {
    const orbit = mode === 'orbit',
      plan = mode === 'plan'
    const near = orbit
      ? [camera.z < 0, camera.x > W, camera.z > D, camera.x < 0]
      : [false, false, false, false]
    walls.forEach(({ g, low }, i) => {
      low.visible = plan || near[i]
      g.visible = !low.visible
    })
    upper.visible = !plan && !near[1]
    ceiling.visible = mode === 'inside'
    pendant.visible = !plan
    pipe.visible = !plan
  }
  return { root, show, walls, materials: m }
}

export { group, mesh, box, cyl, ring, rod, knob, paintedFace, switchPlate, makeWall, batch }
