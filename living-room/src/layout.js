// Existing conditions inferred from IMG_7237, metres. Each run starts at the
// dining end. Local x increases towards the laundry, z towards the range.
import { W, D, wall, bar, fire, pendant, kitchen } from './model.js'

function run(widths) {
  let length = 0
  const units = {}
  for (const [name, width] of Object.entries(widths)) {
    units[name] = { start: length, center: length + width / 2, width }
    length += width
  }
  return { ...units, length }
}
export const sinkRun = run({
  fridge: 0.86,
  prepA: 0.45,
  prepB: 0.45,
  sink: 0.89,
  dishwasher: 0.61,
  end: 0.28,
})
export const cookRun = run({ entry: 1.08, prep: 0.46, range: 0.76, landing: 0.46, tower: 0.78 })
export const K = {
  x: W + wall,
  w: sinkRun.length,
  d: 3.16,
  counter: 0.914,
  depth: 0.63,
  soffit: 2.13,
  upper: 1.405,
  opening: { start: 1.55, width: 0.79 },
  door: { start: 0.12, width: 0.855 },
  window: { center: sinkRun.sink.center, width: 0.93, sill: 1.158, head: 2.076 },
  cart: { x: 1.29, z: 1.39, w: 1.12, d: 0.435, h: 0.92 },
}
export const L = {
  x: K.x + K.w + wall,
  w: 2.24,
  d: 3.2,
  step: 2.24,
  passage: 1.14,
  door: { start: 0.14, width: 0.81 },
  window: { center: 0.834, width: 0.862, sill: 1.115, head: 2.09 },
  pantry: { w: 0.905, d: 0.385, h: 0.785, shelfD: 0.327, heights: [1.28, 1.64, 2.03] },
  tower: { w: 0.53, d: 0.61 },
  dryer: { x: 0.55, w: 0.686, d: 0.785 },
  washer: { x: 1.475, w: 0.694, d: 0.788 },
  ledge: { h: 1.239, d: 0.264 },
  upper: { bottom: 1.54, d: 0.33 },
}
const dining = { x: 0, w: W, d: D }
export const rooms = { all: { x: 0, w: L.x + L.w, d: D }, dining, kitchen: K, laundry: L }
export const tilePitch = 0.34
export const pantryStart = L.step - L.pantry.w - 0.012
export const fridgeDepth = 0.775,
  rangeDepth = 0.706
export const footprints = {
  dining: [[0, 0, W, D]],
  kitchen: [[K.x, 0, K.w, K.d]],
  laundry: [
    [L.x, 0, L.w, L.step],
    [L.x, L.step, L.passage, L.d - L.step],
  ],
}

// Connect the inset floor rectangles at the two cased openings. The same
// footprints drive walking, contact shadows, and plan labels.
export function obstacles(room, cart = true) {
  if (room === 'kitchen') {
    const a = K.cart
    return [
      [0, 0, sinkRun.fridge.width, fridgeDepth],
      [sinkRun.fridge.width, 0, K.w - sinkRun.fridge.width, K.depth],
      [cookRun.entry.width, K.d - K.depth, K.w - cookRun.entry.width, K.depth],
      [cookRun.range.start, K.d - rangeDepth, cookRun.range.width, rangeDepth],
      ...(cart ? [[a.x, a.z, a.w, a.d]] : []),
    ]
  }
  return [
    [0, 0, L.tower.w, L.tower.d],
    ...[L.dryer, L.washer].map((u) => [u.x, 0, u.w, u.d]),
    [L.w - L.pantry.d, pantryStart, L.pantry.d, L.pantry.w],
  ]
}

export function walkable(x, z, cart = true) {
  const r = 0.145
  function within(a, b, w, d) {
    return x >= a + r && z >= b + r && x <= a + w - r && z <= b + d - r
  }
  const doorway = (end, start, width) => within(end - 2 * r, start, wall + 4 * r, width)
  if (doorway(W, kitchen.z, kitchen.width) || doorway(K.x + K.w, K.opening.start, K.opening.width))
    return true
  if (within(0, 0, W, D)) {
    return (
      (x < W - bar.depth - r || z < D - bar.width - r) &&
      Math.hypot(x - fire.x, z - fire.z) > 0.64 &&
      Math.hypot(x - pendant.x, z - pendant.z) > 0.37
    )
  }
  const k = within(K.x, 0, K.w, K.d)
  if (!k && !within(L.x, 0, L.w, L.step) && !within(L.x, 0, L.passage, L.d)) return false
  const u = x - (k ? K.x : L.x)
  return !obstacles(k ? 'kitchen' : 'laundry', cart).some(
    ([a, b, w, d]) => u > a - r && u < a + w + r && z > b - r && z < b + d + r,
  )
}
