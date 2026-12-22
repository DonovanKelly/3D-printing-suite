import * as T from 'three'
import { group, box, cyl, ring, mesh, rod, H, switchPlate, paintedFace } from './model.js'
import { L, pantryStart } from './layout.js'
import { m, V, pi, part, soft, carcass, face, cupboard, frame, handle } from './joinery.js'

const level = (y) => 'Top ≈ ' + Math.round(y * 100) + ' cm above floor'

function storage(parent, east) {
  const p = L.pantry,
    c = pantryStart + p.w / 2
  const base = part(parent, 'Pantry base', L.w, 0, c, p.w, p.d, p.h, level(p.h), -pi / 2)
  carcass(base, p.w, p.h - 0.029, p.d - 0.016, 0.055)
  for (const s of [-1, 1])
    face(base, (s * p.w) / 4, (p.h + 0.026) / 2, p.d - 0.016, p.w / 2, p.h - 0.084, 'shaker')
  soft(base, m.lacquer, 0, p.h - 0.014, p.d / 2, p.w, 0.028, p.d)
  const shelves = group(east, 'Pantry shelving', c)
  const start = p.heights[0] - 0.288,
    end = p.heights.at(-1) + 0.22
  const standards = [-0.43, 0.43].map((t) => t * p.w)
  for (const x of standards) {
    box(shelves, m.panel, x, (start + end) / 2, 0.006, 0.021, end - start, 0.012)
    for (let y = start + 0.017; y < end; y += 0.036) box(shelves, m.seam, x, y, 0.013, 0.004, 0.017, 0.002)
  }
  for (const [i, y] of p.heights.entries()) {
    const g = part(shelves, 'Pantry shelf ' + (i + 1), 0, y - 0.031, 0, p.w, p.shelfD, 0.031, level(y))
    soft(g, m.lacquer, 0, 0.0155, p.shelfD / 2, p.w, 0.031, p.shelfD, 0.002)
    for (const x of standards) {
      box(g, m.shell, x, -0.078, 0.02, 0.019, 0.156, 0.02)
      box(g, m.shell, x, -0.008, p.shelfD * 0.442, 0.017, 0.016, p.shelfD * 0.84)
      rod(g, m.shell, V(x, -0.145, 0.022), V(x, -0.01, p.shelfD * 0.72), 0.009, 5)
    }
  }
  // Contact shade on the wall remains attached to the shelf assembly.
  const panel = m.wall.clone()
  paintedFace(shelves, panel, p.w, H - 0.03, 0, H / 2, 0.002, (x, y) => {
    const value = [p.h, ...p.heights].reduce(
      (l, t) => l - (t > y ? 0.42 : 0.13) * Math.exp(-Math.abs(t - y) * 9),
      0.928,
    )
    const c = value - 0.22 * Math.exp(-20 * (p.w / 2 - x))
    return [c, c, c]
  })
}

function laundryControls(g, w, washer) {
  const controls = group(g, 'Controls', 0, 0.991, 0.149)
  controls.rotation.x = -0.26
  soft(controls, m.enamel, 0, 0, 0, w - 0.018, 0.197, 0.104, 0.024)
  soft(controls, washer ? m.steel : m.panel, 0, 0.008, 0.049, w - 0.052, 0.157, 0.018, 0.008)
  const dial = washer ? 0 : -0.044
  for (let i = 0; i < 20; i++) {
    const a = pi * (0.04 + (1.5 * i) / 19) - 0.72
    box(
      controls,
      m.rim,
      dial + 0.063 * Math.cos(a),
      0.006 + 0.063 * Math.sin(a),
      0.059,
      0.01,
      0.002,
      0.001,
    ).rotation.z = a
  }
  for (const [z, r, mat] of [
    [0.066, 0.045, m.rim],
    [0.079, 0.042, m.chrome],
    [0.094, 0.036, m.enamel],
  ])
    cyl(controls, mat, dial, 0.004, z, r, 0.017).rotation.x = pi / 2
  for (const side of [-1, 1]) {
    const x = side * 0.196
    if (washer) {
      soft(controls, m.glass, x, 0.002, 0.061, 0.188, 0.095, 0.008)
      for (let i = 0; i < 4; i++)
        box(controls, m.shell, x + (i - 1.5) * 0.04, -0.023, 0.066, 0.021, 0.003, 0.002)
    } else {
      for (const j of [-1, 1])
        cyl(controls, m.enamel, x + j * 0.05, 0, 0.067, 0.017, 0.024).rotation.x = pi / 2
    }
  }
}
function machine(root, u, washer) {
  const { x, w, d } = u,
    h = 0.927
  const g = part(
    root,
    washer ? 'Top-load washer' : 'Front-load dryer',
    x + w / 2,
    0,
    0,
    w,
    d,
    1.107,
    washer ? 'Raised lid reaches ≈ 141 cm' : 'Includes rear controls',
  )
  // Leave a small service gap at the back.
  box(g, m.rim, 0, 0.036, d / 2, w - 0.05, 0.056, d - 0.14)
  soft(g, m.enamel, 0, 0.45, (d + 0.066) / 2, w, 0.822, d - 0.066, 0.023)
  if (washer) {
    const center = d - 0.279,
      r = 0.226
    // Real opening through the top deck, finished with a rolled tub rim.
    const shape = new T.Shape()
    shape.moveTo(-w / 2 + 0.007, -0.274)
    shape.lineTo(w / 2 - 0.007, -0.274)
    shape.lineTo(w / 2 - 0.007, center - 0.065)
    shape.lineTo(-w / 2 + 0.007, center - 0.065)
    shape.closePath()
    const hole = new T.Path()
    hole.absarc(0, 0, r, 0, pi * 2, true)
    shape.holes.push(hole)
    const geo = new T.ExtrudeGeometry(shape, {
      depth: 0.057,
      bevelThickness: 0.006,
      bevelSize: 0.006,
      bevelSegments: 2,
      curveSegments: 32,
    })
    mesh(g, m.enamel, geo, 0, 0.858, center).rotation.x = -pi / 2
    cyl(g, m.glass, 0, 0.864, center, r, 0.012)
    ring(g, m.rim, 0, 0.884, center, r - 0.011, 0.011)
    ring(g, m.enamel, 0, 0.917, center, r + 0.008, 0.011)
    box(g, m.steel, 0, h, d - 0.03, 0.157, 0.004, 0.021)
    const lid = group(g, 'Open lid', 0, h, 0.295)
    lid.rotation.x = -0.027
    const height = 0.478
    frame(lid, m.enamel, 0, height / 2, 0, w - 0.066, height, 0.042, 0.038)
    frame(lid, m.steel, 0, height / 2, 0, w - 0.141, height - 0.075, 0.009, 0.03)
    const glass = m.glass.clone()
    glass.transparent = true
    glass.opacity = 0.58
    box(lid, glass, 0, height / 2, 0, w - 0.155, height - 0.09, 0.008)
    for (const s of [-1, 1]) box(lid, m.steel, s * 0.232, 0.027, 0.022, 0.036, 0.032, 0.019)
  } else {
    soft(g, m.enamel, 0, 0.89, (d + 0.066) / 2, w, 0.074, d - 0.066, 0.016)
    box(g, m.shell, 0, 0.481, d, w - 0.094, 0.594, 0.013)
    soft(g, m.enamel, 0, 0.481, d + 0.013, w - 0.103, 0.584, 0.021, 0.009)
    soft(g, m.rim, 0, 0.485, d + 0.024, w - 0.202, 0.432, 0.014, 0.007)
    soft(g, m.glass, 0, 0.485, d + 0.033, w - 0.224, 0.408, 0.008)
    handle(g, w / 2 - 0.081, 0.484, d + 0.023, 0.258, true, m.enamel, 0.014)
  }
  laundryControls(g, w, washer)
}

export function buildLaundry(parent, north, east) {
  const root = group(parent, 'Machine run')
  const pantry = group(parent, 'Pantry run')
  storage(pantry, east)
  const w = L.tower.w,
    d = L.tower.d
  const g = part(root, 'Utility cupboard', w / 2, 0, 0, w, d, H)
  carcass(g, w, H, d, 0.069)
  face(g, 0, 0.7395, d, w, 1.341, 'bar')
  face(g, 0, 1.78, d, w, 0.74, 'bar')
  face(g, 0, (H + 2.15) / 2, d, w, H - 2.15)
  machine(root, L.dryer, false)
  machine(root, L.washer, true)
  const span = L.w - w
  for (let i = 0; i < 2; i++)
    cupboard(
      north,
      i ? 'Above washer' : 'Above dryer',
      w + ((i + 0.5) * span) / 2,
      L.upper.bottom,
      span / 2,
      H - L.upper.bottom - 0.032,
      L.upper.d,
      2,
      'bar',
    )
  const ledge = part(
    north,
    'Machine shelf',
    w + span / 2,
    L.ledge.h - 0.024,
    0,
    span,
    L.ledge.d,
    0.024,
    level(L.ledge.h),
  )
  box(ledge, m.trim, 0, 0.012, L.ledge.d / 2, span, 0.024, L.ledge.d)
  box(ledge, m.shell, 0, -0.031, 0.016, span, 0.062, 0.032)
  switchPlate(north, w + 0.361, 1.098, 0.072, true)
  frame(north, m.trim, L.w - 0.446, 1.066, 0.013, 0.243, 0.186, 0.019, 0.034)
  box(north, m.interior, L.w - 0.446, 1.066, 0.005, 0.214, 0.159, 0.006)
  return { runs: [root, pantry] }
}
