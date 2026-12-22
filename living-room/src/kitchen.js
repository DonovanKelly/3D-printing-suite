import * as T from 'three'
import { group, box, mesh, cyl, ring, rod, switchPlate, H, paintedFace } from './model.js'
import { K, sinkRun as S, cookRun as C, fridgeDepth, rangeDepth } from './layout.js'
import { randomSequence } from './finishes.js'
import { m, V, pi, part, soft, handle, carcass, face, cupboard, frame } from './joinery.js'

const top = K.counter,
  thickness = 0.035,
  under = top - thickness,
  depth = K.depth - 0.025
const drawer = 0.156,
  toe = 0.095
const sides = [-1, 1]

function base(parent, u, name, side = 1, sink = false) {
  const { width: w, center: x } = u
  const g = part(parent, name, x, 0, 0, w, depth, under)
  if (sink) {
    // Leave the inside free for the bowls.
    for (const s of sides) box(g, m.shell, (s * (w - 0.019)) / 2, under / 2, 0.29, 0.019, under, 0.58)
    box(g, m.interior, 0, toe / 2, 0.268, w, toe, 0.536)
    box(g, m.seam, 0, (under + toe) / 2, depth - 0.024, w, under - toe, 0.008)
  } else carcass(g, w, under, depth, toe)
  face(g, 0, under - drawer / 2, depth, w, drawer, sink ? 'plain' : 'drawer')
  const h = under - toe - drawer
  if (sink) {
    for (const s of sides) face(g, (s * w) / 4, toe + h / 2, depth, w / 2, h, 'base', -s)
  } else face(g, 0, toe + h / 2, depth, w, h, 'base', side)
}

function slab(parent, a, b) {
  const g = part(
    parent,
    'Countertop',
    (a + b) / 2,
    under,
    0,
    b - a,
    K.depth,
    thickness,
    'Surface ≈ 91 cm above floor',
  )
  soft(g, m.stone, 0, thickness / 2, K.depth / 2, b - a, thickness, K.depth, 0.003)
}
function sink(parent) {
  const x = S.sink.center,
    w = 0.81,
    d = 0.49,
    front = 0.571,
    back = front - d
  slab(parent, S.fridge.width, x - w / 2)
  slab(parent, x + w / 2, K.w)
  const g = part(parent, 'Double sink', x, top, 0, w, d, 0.19, 'Counter ≈ 91 cm above floor')
  for (const [start, end] of [
    [0, back],
    [front, K.depth],
  ])
    box(g, m.stone, 0, -thickness / 2, (start + end) / 2, w, thickness, end - start)
  for (const s of sides) {
    soft(g, m.enamel, 0, 0.004, s > 0 ? front : back, w + 0.024, 0.016, s > 0 ? 0.04 : 0.093)
    soft(g, m.enamel, s * (w / 2 - 0.007), 0.003, (front + back) / 2, 0.042, 0.018, d)
  }
  soft(g, m.enamel, 0, -0.079, 0.336, 0.029, 0.18, d - 0.019)
  for (const s of sides) {
    const cx = s * 0.196
    for (const t of sides) {
      box(g, m.enamel, cx + t * 0.184, -0.081, 0.336, 0.014, 0.17, 0.445)
      box(g, m.enamel, cx, -0.081, 0.336 + t * 0.22, 0.38, 0.17, 0.017)
    }
    soft(g, m.shell, cx, -0.16, 0.336, 0.375, 0.027, 0.446, 0.012)
    cyl(g, m.steel, cx, -0.145, 0.282, 0.046, 0.004)
    cyl(g, m.iron, cx, -0.142, 0.282, 0.032, 0.003)
    ring(g, m.chrome, cx, -0.139, 0.282, 0.037, 0.003)
  }
  const tap = group(g, 'Gooseneck faucet', 0, 0.012, 0.082)
  soft(tap, m.chrome, 0, 0.004, 0, 0.218, 0.011, 0.05)
  cyl(tap, m.chrome, 0, 0.052, 0, 0.025, 0.104, 0.018)
  const arc = new T.CatmullRomCurve3([
    V(0, 0.09, 0),
    V(0, 0.245, 0.018),
    V(0, 0.302, 0.084),
    V(0, 0.302, 0.148),
    V(0, 0.242, 0.19),
  ])
  mesh(tap, m.chrome, new T.TubeGeometry(arc, 30, 0.012, 12, false), 0, 0, 0)
  cyl(tap, m.steel, 0, 0.222, 0.19, 0.018, 0.055, 0.015)
  rod(tap, m.chrome, V(0.019, 0.074, 0), V(0.102, 0.105, 0.043), 0.007)
  cyl(tap, m.chrome, 0.167, 0.03, 0, 0.015, 0.06)
  rod(tap, m.chrome, V(0.167, 0.06, 0), V(0.167, 0.06, 0.06), 0.006)
}
function backsplash(g, x, end, height, seed) {
  const rng = randomSequence(seed)
  const shades = [0xc6b39a, 0xe3d7c5, 0xf4ebdd, 0xd1c2ab, 0xf0e6d3, 0xc8bda8].map((c) => new T.Color(c))
  const mat = new T.MeshStandardMaterial({ name: 'Limestone mosaic', vertexColors: true, roughness: 0.43 })
  box(g, m.panel, (x + end) / 2, (top + height) / 2, 0.006, end - x, height - top, 0.012)
  for (let y = top; y < height - 0.003;) {
    const h = Math.min(height - y, [0.022, 0.031, 0.042][Math.floor(rng() * 3)])
    for (let a = x; a < end - 0.003;) {
      const w = Math.min(end - a, 0.046 + rng() * 0.107)
      const tile = box(g, mat, a + w / 2, y + h / 2, 0.013, w - 0.0018, h - 0.0018, 0.004)
      const tint = shades[Math.floor(rng() * shades.length)]
        .clone()
        .multiplyScalar(1 - 0.28 * Math.exp(-13 * (height - y - h)) - 0.16 * Math.exp(-20 * (y - top)))
      const c = tile.geometry.attributes.position
      tile.geometry.setAttribute(
        'color',
        new T.Float32BufferAttribute(Array.from({ length: c.count }, () => tint.toArray()).flat(), 3),
      )
      a += w
    }
    y += h
  }
}
function steelFront(g, w, y, h, d) {
  soft(g, m.steel, 0, y, d - 0.024, w, h, 0.047, 0.009)
  const mat = m.steel.clone()
  mat.metalness = 0.46
  paintedFace(g, mat, w - 0.015, h - 0.015, 0, y, d, (x, u) => {
    const f = 0.84 + 0.24 * Math.sin(7 * x + u) + 0.14 * Math.sin(14 * x - 2 * u) + 0.08 * u
    return [f, f, f]
  })
}
function coldStorage(parent) {
  const w = S.fridge.width - 0.035,
    d = fridgeDepth
  const g = part(parent, 'Refrigerator', S.fridge.center - 0.008, 0, 0, w, d, 1.787, 'Bottom freezer')
  box(g, m.steel, 0, 0.903, (d - 0.08) / 2, w - 0.01, 1.727, d - 0.08)
  box(g, m.rim, 0, 0.903, d - 0.067, w, 1.727, 0.04)
  for (const s of sides) box(g, m.rim, s * (w / 2 - 0.08), 0.03, d - 0.09, 0.075, 0.06, 0.1)
  steelFront(g, w, 0.338, 0.554, d)
  steelFront(g, w, 1.207, 1.152, d)
  for (const vertical of [true, false]) {
    const x = vertical ? w / 2 - 0.057 : 0,
      y = vertical ? 1.158 : 0.559
    const curve = (u) =>
      V(x + (vertical ? 0 : u * 0.36), y + (vertical ? u * 0.464 : 0), d + 0.022 + 0.037 * (1 - u * u))
    const path = new T.CatmullRomCurve3([-1, -0.5, 0, 0.5, 1].map(curve))
    mesh(g, m.chrome, new T.TubeGeometry(path, 16, 0.015, 10), 0, 0, 0)
    for (const s of sides) rod(g, m.chrome, curve(s), curve(s).add(V(0, 0, -0.024)), 0.015)
  }
}
function dishwasher(parent) {
  const { center, width } = S.dishwasher
  const g = part(parent, 'Dishwasher', center, 0, 0, width, 0.612, under)
  box(g, m.rim, 0, 0.434, 0.296, width - 0.005, 0.863, 0.563)
  steelFront(g, width - 0.009, 0.486, 0.774, 0.612)
  soft(g, m.iron, 0, 0.798, 0.613, 0.371, 0.046, 0.011)
  soft(g, m.steel, 0, 0.82, 0.623, 0.382, 0.017, 0.018)
  box(g, m.blue, 0.236, 0.838, 0.615, 0.01, 0.01, 0.003)
}
function stove(parent) {
  const { center, width } = C.range,
    w = width - 0.009
  const g = part(parent, 'Gas range', K.w - center, 0, 0, w, rangeDepth, 1.178, 'Cooktop ≈ 91 cm above floor')
  const d = rangeDepth
  box(g, m.interior, 0, 0.453, 0.319, w - 0.006, 0.876, 0.617)
  soft(g, m.enamel, 0, 0.895, 0.335, w, 0.039, 0.665)
  soft(g, m.enamel, 0, 0.993, 0.066, w, 0.369, 0.127, 0.019)
  const control = group(g, 'Clock and timer', 0, 1.09, 0.131)
  control.rotation.x = -0.11
  soft(control, m.shell, 0, 0, 0, 0.348, 0.108, 0.021)
  box(control, m.glass, 0, 0.016, 0.011, 0.107, 0.048, 0.005)
  for (let i = 0; i < 4; i++) box(control, m.blue, (i - 1.5) * 0.015, 0.016, 0.014, 0.008, 0.014, 0.002)
  for (let s of sides)
    for (let i = 0; i < 4; i++)
      for (let j = 0; j < 3; j++)
        box(control, m.interior, s * (0.074 + i * 0.022), j * 0.021 - 0.026, 0.012, 0.015, 0.012, 0.004)
  soft(g, m.enamel, 0, 0.12, 0.654, w, 0.171, 0.089)
  soft(g, m.enamel, 0, 0.456, 0.652, w, 0.485, 0.094)
  soft(g, m.rim, 0, 0.442, 0.698, w - 0.113, 0.307, 0.012, 0.006)
  soft(g, m.glass, 0, 0.442, 0.705, w - 0.137, 0.28, 0.008)
  handle(g, 0, 0.65, 0.702, w - 0.099, false, m.enamel, 0.017)
  soft(g, m.enamel, 0, 0.804, 0.661, w, 0.155, 0.092, 0.014)
  for (let i = -2; i <= 2; i++) {
    const x = i * 0.147
    cyl(g, m.shell, x, 0.822, 0.71, 0.039, 0.012).rotation.x = pi / 2
    cyl(g, m.enamel, x, 0.822, 0.729, 0.032, 0.029).rotation.x = pi / 2
    soft(g, m.lacquer, x, 0.823, 0.745, 0.014, 0.059, 0.019)
    box(g, m.rim, x, 0.865, 0.709, 0.003, 0.008, 0.002)
    for (let j = 0; j < 3; j++) box(g, m.rim, x, 0.757 + j * 0.009, 0.708, 0.089, 0.004, 0.004)
  }
  for (const s of sides) {
    const x = (s * w) / 4
    for (const z of [0.165, 0.421, 0.652]) box(g, m.iron, x, 0.948, z, w / 2 - 0.028, 0.019, 0.016)
    for (const t of sides) box(g, m.iron, x + t * (w / 4 - 0.016), 0.948, 0.408, 0.016, 0.019, 0.504)
    for (const z of [0.289, 0.539]) {
      const r = z > 0.5 ? 0.059 : 0.043
      cyl(g, m.steel, x, 0.922, z, r + 0.01, 0.018)
      cyl(g, m.iron, x, 0.933, z, r, 0.011)
      for (let i = 0; i < 8; i++) {
        const a = (i * pi) / 4
        const l = i % 2 === 1 ? 0.171 : i % 4 === 0 ? 0.169 : 0.119
        const p = (l + 0.065) / 2
        box(g, m.iron, x + Math.cos(a) * p, 0.951, z + Math.sin(a) * p, l - 0.06, 0.018, 0.012).rotation.y =
          -a
      }
    }
  }
}
function microwave(parent) {
  const { width: w, center } = C.tower
  const g = part(parent, 'Microwave drawers', K.w - center, 0, 0, w, depth, under)
  carcass(g, w, under, depth, toe)
  let y = toe
  for (const h of [0.31, 0.282, under - toe - 0.592]) {
    face(g, 0, y + h / 2, depth, w, h, 'drawer')
    y += h
  }
  box(g, m.lacquer, 0, under + 0.017, depth / 2, w, 0.034, depth)
  const upper = group(parent, 'Microwave surround', K.w - center, top, 0)
  for (const s of sides) box(upper, m.trim, s * (w / 2 - 0.015), 0.606, 0.301, 0.03, 1.214, 0.602)
  box(upper, m.shell, 0, 0.278, 0.02, w - 0.052, 0.567, 0.032)
  cupboard(upper, 'Tower upper', 0, 0.561, w - 0.056, K.soffit - top - 0.561, 0.602, 1)
  const oven = part(upper, 'Microwave', -0.022, 0.007, 0.112, 0.583, 0.44, 0.339)
  soft(oven, m.iron, 0, 0.169, 0.22, 0.583, 0.333, 0.427)
  soft(oven, m.steel, 0, 0.178, 0.431, 0.583, 0.318, 0.019)
  box(oven, m.glass, 0, 0.18, 0.444, 0.569, 0.259, 0.012)
  box(oven, m.stove, -0.056, 0.182, 0.451, 0.365, 0.204, 0.005)
  handle(oven, 0.169, 0.18, 0.45, 0.223, true, m.steel, 0.009)
  box(oven, m.blue, 0.23, 0.281, 0.451, 0.042, 0.011, 0.001)
  for (let i = 0; i < 3; i++)
    for (let j = 0; j < 7; j++)
      box(oven, m.steel, 0.204 + i * 0.026, 0.091 + j * 0.022, 0.451, 0.013, 0.006, 0.001)
  return upper
}
function rollingCart(parent) {
  const { x, z, w, d, h } = K.cart
  const g = part(parent, 'Rolling island', x + w / 2, 0, z + d / 2, w, d, h, 'Movable • maple top')
  for (const s of sides)
    for (const t of sides) {
      const cx = (w / 2 - 0.077) * s,
        cz = (d / 2 - 0.061) * t
      cyl(g, m.iron, cx, 0.031, cz, 0.031, 0.028).rotation.x = pi / 2
      cyl(g, m.steel, cx, 0.032, cz, 0.013, 0.03).rotation.x = pi / 2
      box(g, m.steel, cx, 0.064, cz, 0.029, 0.062, 0.022)
    }
  box(g, m.shell, 0, 0.477, 0, w - 0.058, 0.77, d - 0.068)
  box(g, m.lacquer, 0, 0.106, 0, w - 0.044, 0.038, d - 0.028)
  for (const s of sides) {
    const doors = group(g, 'Island panels', 0, 0, s * (d / 2 - 0.026), s < 0 ? pi : 0)
    for (const t of sides) face(doors, (t * (w - 0.078)) / 4, 0.5, 0.004, (w - 0.078) / 2, 0.743, 'shaker')
    box(g, m.lacquer, s * (w / 2 - 0.034), 0.473, 0, 0.021, 0.791, d - 0.036)
  }
  for (let i = 0; i < 8; i++) soft(g, m.block, 0, h - 0.017, ((i - 3.5) * d) / 8, w, 0.034, d / 8, 0.00065)
  return g
}
export function buildKitchen(root, north, south) {
  const sinkSide = group(root, 'Sink run')
  const rangeSide = group(root, 'Cooking run', K.w, 0, K.d, pi)
  // The cook run is indexed west to east even though its local axis reverses.
  coldStorage(sinkSide)
  base(sinkSide, S.prepA, 'Prep cabinet A')
  base(sinkSide, S.prepB, 'Prep cabinet B', -1)
  base(sinkSide, S.sink, 'Sink base', 1, true)
  sink(sinkSide)
  dishwasher(sinkSide)
  base(sinkSide, S.end, 'End cabinet', -1)
  for (const [u, b, name] of [
    [C.prep, 1, 'Door-side base'],
    [C.landing, -1, 'Landing base'],
  ]) {
    base(rangeSide, { ...u, center: K.w - u.center }, name, b)
    slab(rangeSide, K.w - u.start - u.width, K.w - u.start)
  }
  stove(rangeSide)
  const surround = microwave(rangeSide)
  const start = S.fridge.width
  const a = K.window.center - K.window.width / 2 - 0.061,
    b = K.w - a - K.window.width - 0.122
  const upper = (g, x, w, y, count, name, d = 0.328) => cupboard(g, name, x, y, w, K.soffit - y, d, count)
  upper(north, start / 2, start, 1.815, 2, 'Over fridge')
  upper(north, (start + a) / 2, a - start, K.upper, 2, 'Over prep')
  upper(north, K.w - b / 2, b, K.upper, 2, 'Over dishwasher')
  box(north, m.trim, start - 0.01, K.soffit / 2, 0.311, 0.02, K.soffit, 0.622)
  backsplash(north, start, a + 0.012, K.upper, 517)
  backsplash(north, a + 0.012, K.w - b - 0.012, K.window.sill - 0.026, 838)
  backsplash(north, K.w - b - 0.012, K.w, K.upper, 201)
  const service = group(north, 'Backsplash outlets', 0, 0, 0.016)
  for (const x of [start + 0.158, K.w - 0.333]) switchPlate(service, x, 1.116, 0.072, true)
  const stop = K.w - C.entry.width
  for (const u of [C.prep, C.landing])
    upper(south, K.w - u.center, u.width, K.upper, 1, u === C.prep ? 'Door-side upper' : 'Landing upper')
  upper(south, K.w - C.range.center, C.range.width, 1.771, 2, 'Hood cupboard')
  const hood = part(south, 'Range hood', K.w - C.range.center, 1.61, 0, C.range.width, 0.468, 0.16)
  box(hood, m.lacquer, 0, 0.081, 0.165, C.range.width, 0.16, 0.33)
  soft(hood, m.enamel, 0, 0.043, 0.234, C.range.width, 0.079, 0.468)
  box(hood, m.steel, 0, 0.003, 0.193, 0.654, 0.01, 0.312)
  for (let i = 0; i < 3; i++) box(hood, m.rim, 0.241 + i * 0.025, 0.047, 0.468, 0.016, 0.009, 0.005)
  backsplash(south, C.tower.width, stop, K.upper, 615)
  backsplash(
    south,
    K.w - C.range.center - C.range.width / 2,
    K.w - C.range.center + C.range.width / 2,
    1.614,
    600,
  )
  const sockets = group(south, 'Cooking outlets', 0, 0, 0.016)
  for (const u of [C.prep, C.landing]) switchPlate(sockets, K.w - u.center, 1.119, 0.072, true)
  for (const [g, end] of [
    [north, K.w],
    [south, stop],
  ]) {
    box(g, m.wall, end / 2, (H + K.soffit) / 2, 0.185, end, H - K.soffit, 0.37)
    box(g, m.trim, end / 2, K.soffit + 0.022, 0.374, end, 0.044, 0.022)
    box(g, m.trim, end / 2, H - 0.021, 0.378, end, 0.042, 0.041)
  }
  cyl(north, m.white, K.window.center, K.soffit - 0.003, 0.209, 0.055, 0.009)
  const island = rollingCart(root)
  return { island, surround, runs: [sinkSide, rangeSide] }
}
