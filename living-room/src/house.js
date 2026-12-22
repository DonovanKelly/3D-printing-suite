import * as T from 'three'
import {
  buildRoom,
  H,
  wall,
  kitchen,
  group,
  box,
  cyl,
  knob,
  makeWall,
  switchPlate,
  paintedFace,
  batch,
} from './model.js'
import { K, L, obstacles, tilePitch } from './layout.js'
import { prepare, m, pi, panelDoor, sash } from './joinery.js'
import { buildKitchen } from './kitchen.js'
import { buildLaundry } from './laundry.js'

function tiledFloor(parent, room, layout) {
  const g = group(parent, 'Tile floor')
  const rects = obstacles(room, false)
  const ox = K.x + K.w - 0.16 - layout.x,
    oz = 1.903
  const laundry = layout === L
  function light(x, z) {
    const distance = Math.min(
      ...rects.map(([u, v, w, d]) =>
        Math.hypot(Math.max(u - x, 0, x - u - w), Math.max(v - z, 0, z - v - d)),
      ),
    )
    const rim = Math.min(
      x,
      z,
      (laundry && z > L.step ? L.passage : layout.w) - x,
      (laundry && x > L.passage ? L.step : layout.d) - z,
      layout.w - x,
    )
    const sun = laundry ? Math.hypot(L.w - x, z - L.window.center) : Math.hypot(x - K.window.center, z)
    const c = Math.max(
      0.19,
      0.92 - 0.23 * Math.exp(-12 * rim) - 0.31 * Math.exp(-5 * distance) - 0.38 * Math.exp(-29 * distance),
    )
    const daylight = 0.38 * Math.exp(-(sun ** 2) / 1.74)
    return [c + daylight * 0.81, c + daylight, c + daylight * 1.2]
  }
  function zone(z, w, d, top, bottom) {
    box(g, m.plinth, (w + wall) / 2, -0.089, z + (d + bottom - top) / 2, w + wall, 0.172, d + top + bottom)
    box(g, m.grout, (w + wall) / 2, -0.004, z + (d + bottom - top) / 2, w + wall, 0.009, d + top + bottom)
    const t = tilePitch
    for (let i = ox + Math.floor(-ox / t) * t; i < w; i += t) {
      for (let j = oz + Math.floor((z - oz) / t) * t; j < z + d; j += t) {
        const x0 = Math.max(i + 0.002, 0),
          x1 = Math.min(i + t - 0.002, w)
        const z0 = Math.max(j + 0.002, z),
          z1 = Math.min(j + t - 0.002, z + d)
        if (x1 - x0 <= 0.001 || z1 - z0 <= 0.001) continue
        paintedFace(
          g,
          m.floor,
          x1 - x0,
          z1 - z0,
          (x1 + x0) / 2,
          0.002,
          (z1 + z0) / 2,
          light,
          -pi / 2,
          (u, v) => [(u - i) / t, (v - j) / t],
        )
      }
    }
  }
  if (laundry) {
    zone(0, L.w, L.step, wall, 0)
    zone(L.step, L.passage, L.d - L.step, 0, wall)
    box(g, m.plinth, (L.passage + L.w) / 2 + wall, -0.089, L.step + wall / 2, L.w - L.passage, 0.172, wall)
  } else {
    zone(0, K.w, K.d, wall, wall)
    // Continue the grid through the open passage to the laundry.
    for (let j = oz - 2 * tilePitch; j < oz + 2 * tilePitch; j += tilePitch) {
      const a = Math.max(j + 0.002, K.opening.start),
        b = Math.min(j + tilePitch - 0.002, K.opening.start + K.opening.width)
      if (a >= b) continue
      paintedFace(
        g,
        m.floor,
        wall,
        b - a,
        K.w + wall / 2,
        0.005,
        (a + b) / 2,
        () => [0.84, 0.84, 0.84],
        -pi / 2,
      )
    }
  }
  return g
}
// Shade the cart footprint on the floor. The alternate colours let the
// viewer hide the island without leaving its shadow behind.
function islandContact(floor) {
  const tile = floor.children.find((child) => child.material === m.floor)
  const { position, color } = tile.geometry.attributes
  const bare = color.array.slice()
  const a = K.cart
  for (let i = 0; i < position.count; i++) {
    const x = position.getX(i),
      z = position.getZ(i)
    const r = Math.hypot(Math.max(a.x - x, 0, x - a.x - a.w), Math.max(a.z - z, 0, z - a.z - a.d))
    const amount = 1 - 0.59 * Math.exp(-13 * r)
    for (let j = 0; j < 3; j++) color.array[i * 3 + j] *= amount
  }
  const shaded = color.array.slice()
  let present = true
  return (visible) => {
    if (present === visible) return
    color.array.set(visible ? shaded : bare)
    color.needsUpdate = true
    present = visible
  }
}

function ceiling(root, layout) {
  const g = group(root, 'Ceiling and lighting')
  if (layout === K) {
    box(g, m.wall, K.w / 2, H + 0.054, K.d / 2, K.w, 0.108, K.d)
    for (const x of [0.93, 2.72])
      for (const z of [0.84, K.d - 0.84]) {
        cyl(g, m.panel, x, H - 0.003, z, 0.082, 0.008)
        cyl(g, m.white, x, H - 0.008, z, 0.069, 0.005)
      }
  } else {
    box(g, m.wall, L.w / 2, H + 0.054, L.step / 2, L.w, 0.108, L.step)
    box(g, m.wall, L.passage / 2, H + 0.054, (L.d + L.step) / 2, L.passage, 0.108, L.d - L.step)
    cyl(g, m.steel, 1.069, H - 0.021, 1.443, 0.168, 0.046)
    knob(g, m.white, 1.069, H - 0.042, 1.443, 0.155).scale.y = 0.48
    cyl(g, m.chrome, 1.069, H - 0.121, 1.443, 0.014, 0.015)
  }
  return g
}
function cutout({ center, width, sill, head }) {
  return [center - width / 2, center + width / 2, sill, head]
}
function doorGap(layout) {
  const { start, width } = layout.door
  return [layout.w - start - width, layout.w - start, 0, 2.034]
}
function backCasing(parent, start, width, layout) {
  const g = group(parent, 'Passage casing', layout.x, 0, start + width / 2, pi / 2)
  for (const s of [-1, 1]) box(g, m.trim, s * (width / 2 + 0.027), 1.015, 0.012, 0.054, 2.03, 0.024)
  box(g, m.trim, 0, 2.057, 0.012, width + 0.108, 0.054, 0.024)
  if (layout === K) switchPlate(g, start + width / 2 - 2.58, 1.187, 0.117)
  return g
}
function extension(root, layout) {
  const k = layout === K,
    { x, w, d, window } = layout
  const g = group(root, k ? 'Kitchen' : 'Laundry', x)
  const walls = []
  function wallAt(id, title, x, z, len, openings = [], ends = [0, len]) {
    const pair = makeWall(g, id, title, x, z, (-id * pi) / 2, len, openings, ends)
    walls.push({ ...pair, id })
    return pair
  }
  const floor = tiledFloor(g, k ? 'kitchen' : 'laundry', layout)
  const top = ceiling(g, layout)
  const north = wallAt(0, k ? 'Sink wall' : 'Machine wall', 0, 0, w, k ? [cutout(window)] : [], [0, w + wall])
  const east = wallAt(
    1,
    k ? 'Laundry passage' : 'Window and pantry',
    w,
    0,
    k ? d : L.step,
    k ? [[K.opening.start, K.opening.start + K.opening.width, 0, 2.03]] : [cutout(window)],
  )
  const end = k ? w : L.passage
  const south = wallAt(
    2,
    k ? 'Range wall' : 'Laundry door wall',
    end,
    d,
    end,
    [doorGap({ ...layout, w: end })],
    [-wall, end],
  )
  if (!k) {
    wallAt(2, 'Return', w, L.step, w - L.passage, [], [-wall, w - L.passage])
    const jog = wallAt(1, 'Door recess', L.passage, L.step + wall, d - L.step - wall)
    switchPlate(jog.g, 0.211, 1.178)
    if (L.d > K.d + wall) wallAt(3, 'Partition end', 0, d, d - K.d - wall)
  }
  sash(k ? north.g : east.g, window, !k)
  panelDoor(south.g, end, layout.door, k)
  const fixtures = k ? buildKitchen(g, north.g, south.g) : buildLaundry(g, north.g, east.g)
  // The previous room owns the shared wall. This short reverse elevation
  // only appears when it is the only room on screen.
  const a = k ? kitchen.z : K.opening.start,
    b = k ? kitchen.width : K.opening.width
  const west = wallAt(3, 'Isolated partition', 0, d, d, [[d - a - b, d - a, 0, 2.03]], [-wall, d + wall])
  for (const o of [west.g, west.low]) o.userData.preview = true
  if (k) switchPlate(west.g, d - 2.58, 1.187, 0.117)
  batch(g)
  return { root: g, top, floor, walls, west, fixtures, east, south, contact: k ? islandContact(floor) : null }
}

export function buildHouse() {
  const dining = buildRoom()
  prepare(dining.materials)
  const root = new T.Group()
  root.name = 'Existing layout'
  root.add(dining.root)
  const k = extension(root, K),
    l = extension(root, L)
  const backK = backCasing(root, kitchen.z, kitchen.width, K)
  const backL = backCasing(root, K.opening.start, K.opening.width, L)
  batch(backK)
  batch(backL)
  function show(mode, camera, room, cart, index) {
    const inside = mode === 'inside',
      plan = mode === 'plan',
      both = inside || room === 'all'
    dining.root.visible = both || room === 'dining'
    dining.show(mode, camera)
    k.root.visible = both || room === 'kitchen'
    l.root.visible = both || room === 'laundry'
    const elevation = mode === 'wall'
    for (const wing of [k, l]) {
      wing.top.visible = inside
      wing.floor.visible = !elevation
      wing.fixtures.runs.forEach((run, i) => (run.visible = !elevation || i === index))
      for (const { g, low, id } of wing.walls) {
        if (elevation) {
          const side = index === 0 ? 0 : wing === k ? 2 : 1
          g.visible = id === side && g.name !== 'Door recess'
          low.visible = false
          continue
        }
        if (id === 3 && g === wing.west.g && both) {
          g.visible = low.visible = false
          continue
        }
        const p = g.getWorldPosition(new T.Vector3())
        const near = [camera.z < p.z, camera.x > p.x, camera.z > p.z, camera.x < p.x][id]
        const obscuresPantry = wing === l && g.name === 'Door recess' && camera.z > L.step
        low.visible = plan || (!inside && (near || obscuresPantry))
        g.visible = !low.visible
      }
    }
    k.fixtures.surround.visible = k.south.g.visible
    k.fixtures.island.visible = cart && !elevation
    k.contact(cart)
    backK.visible = both && dining.walls[1].g.visible
    backL.visible = both && k.east.g.visible
  }
  return { root, show }
}
