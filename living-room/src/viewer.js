import * as T from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js'
import { D, H, hall, sideRoom } from './model.js'
import { buildHouse } from './house.js'
import { K, L, rooms, footprints, walkable } from './layout.js'
import { annotate, elevation as showElevation } from './plan.js'

const $ = (selector) => document.querySelector(selector)
const all = (selector) => document.querySelectorAll(selector)
const canvas = $('#scene'),
  status = $('#status')
const clamp = T.MathUtils.clamp
const touch = matchMedia('(pointer: coarse)').matches
const V = (...args) => new T.Vector3(...args)
let renderer
try {
  renderer = new T.WebGLRenderer({ canvas, alpha: true, antialias: true, preserveDrawingBuffer: true })
} catch (error) {
  status.innerHTML =
    'WebGL 2 is unavailable. <a href="overview.jpg">See the room</a> or <a href="room.glb">open the 3D file</a>.'
  throw error
}
renderer.toneMapping = T.NeutralToneMapping
renderer.toneMappingExposure = 1.06
renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
const scene = new T.Scene()
const room = buildHouse()
scene.add(room.root)
const camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.01, 50)
const view = new T.PerspectiveCamera(67, 1, 0.025, 45)
const env = new RoomEnvironment()
const gen = new T.PMREMGenerator(renderer)
scene.environment = gen.fromScene(env, 0.035).texture
scene.environmentIntensity = 0.35
env.dispose()
gen.dispose()
const sky = new T.HemisphereLight(0xfffef8, 0xf3ece5, 1.48)
const fill = new T.DirectionalLight(0xfffcf5, 0.79)
fill.position.set(4, 7, 2)
const bounce = new T.DirectionalLight(0xedf6ff, 0.64)
bounce.position.set(-5, 4, -4)
scene.add(sky, fill, bounce)

// Draw a diffuse shadow below the miniature without introducing any
// ground geometry into the downloadable model.
function studioShadow(name) {
  const { x, w, d } = rooms[name]
  const c = document.createElement('canvas')
  const scale = 105
  c.width = (w + 2) * scale
  c.height = (d + 2) * scale
  const ctx = c.getContext('2d')
  const shapes = name === 'all' ? Object.values(footprints).flat() : footprints[name]
  for (const [blur, alpha, offset] of [
    [36, 0.21, 14],
    [11, 0.16, 4],
    [4, 0.15, 0],
  ]) {
    ctx.filter = 'blur(' + blur + 'px)'
    ctx.fillStyle = 'rgba(48,34,18,' + alpha + ')'
    ctx.beginPath()
    for (const [a, b, c, e] of shapes)
      ctx.rect(
        (a - x + 0.88) * scale + offset,
        (b + 0.88) * scale + offset,
        (c + 0.24) * scale,
        (e + 0.24) * scale,
      )
    ctx.fill()
  }
  const mat = new T.MeshBasicMaterial({ map: new T.CanvasTexture(c), transparent: true, depthWrite: false })
  const p = new T.Mesh(new T.PlaneGeometry(w + 2, d + 2), mat)
  p.rotation.x = -Math.PI / 2
  p.position.set(x + w / 2, -0.18, d / 2)
  scene.add(p)
  return p
}
const shadows = {}

// A soft falloff beyond the jambs shows the floor changes seen in the
// video. These cues are only visible from inside and stay out of the GLB.
const thresholds = new T.Group()
scene.add(thresholds)
function threshold(x, z, rotation, kind) {
  const g = new T.Group()
  g.position.set(x, 0, z)
  g.rotation.y = rotation
  thresholds.add(g)
  const corridor = kind === 'hall'
  const floor = new T.PlaneGeometry(corridor ? hall : 8, 3, 128, 80)
  const colors = [],
    coord = floor.attributes.position
  for (let i = 0; i < coord.count; i++) {
    const u = coord.getX(i),
      v = coord.getY(i) + 1.5
    let c
    if (corridor) {
      c = new T.Color(0xb08a60).multiplyScalar(
        (1 - 0.6 * Math.exp(-v * 2)) * (0.96 + 0.09 * Math.cos(Math.floor(u * 8) * 38)),
      )
    } else c = new T.Color(0xaaaeb0).multiplyScalar(0.73 + 0.17 * Math.sin(56 * u + 93 * v))
    c.lerp(new T.Color(corridor ? 0x98836a : 0xf4f1e9), Math.min(1, Math.pow(v / 2.58, 1.5)))
    colors.push(c.r, c.g, c.b)
  }
  floor.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
  const floorMaterial = new T.MeshBasicMaterial({ vertexColors: true })
  const p = new T.Mesh(floor, floorMaterial)
  p.rotation.x = -Math.PI / 2
  p.position.z = -1.5
  g.add(p)
  if (corridor)
    for (let dir of [-1, 1]) {
      const panel = new T.Mesh(
        new T.BoxGeometry(0.025, H, 3),
        new T.MeshBasicMaterial({ color: dir > 0 ? 0xc6bfb1 : 0xb3ae9f }),
      )
      panel.position.set(dir * (hall / 2 + 0.012), H / 2, -1.5)
      const base = new T.Mesh(new T.BoxGeometry(0.02, 0.08, 3), new T.MeshBasicMaterial({ color: 0xe2dacc }))
      base.position.set(dir * (hall / 2 - 0.01), 0.04, -1.5)
      g.add(panel, base)
    }
  const fade = new T.PlaneGeometry(corridor ? hall : 8, H, 1, 12)
  const grad = []
  for (let i = 0; i < fade.attributes.position.count; i++) {
    const t = fade.attributes.position.getY(i) / H + 0.5
    const c = new T.Color(corridor ? 0x98836a : 0xf4f1e9)
    if (corridor) c.lerp(new T.Color(0xcabfac), t)
    else c.lerp(new T.Color(0xe2f1f1), Math.min(1, t * 3))
    grad.push(c.r, c.g, c.b)
  }
  fade.setAttribute('color', new T.Float32BufferAttribute(grad, 3))
  const backdrop = new T.Mesh(fade, new T.MeshBasicMaterial({ vertexColors: true }))
  backdrop.position.set(0, H / 2, -3)
  g.add(backdrop)
}
threshold(-0.125, D - hall / 2, Math.PI / 2, 'hall')
threshold(sideRoom.x + sideRoom.width / 2, D + 0.125, Math.PI, 'carpet')

const poses = {
  dining: [
    ['Fireplace', 3.4, 3.16, 1.23, 0.27, -0.155],
    ['Window', 1.46, 3.55, 4.54, 0.42, -0.135],
    ['Built-in', 1.76, 1.12, 5.16, 3.45, -0.125],
    ['Hall', 4.91, 1.89, 0.18, 3, -0.14],
  ],
  kitchen: [
    ['Doorway', -0.29, 1.91, 3.49, 1.49, -0.19],
    ['Sink', 1.73, 2.24, 1.91, 0.14, -0.235],
    ['Range', 2.24, 0.91, 2.27, 3, -0.22],
    ['Fridge', 3.13, 1.85, 0.18, 0.5, -0.186],
  ],
  laundry: [
    ['Machines', 0.614, 2.232, 1.106, 0.19, -0.213],
    ['Pantry', -0.38, 1.82, 2.2, 1.444, -0.138],
    ['Door', 0.586, 1.055, 0.582, 3.2, -0.193],
  ],
}
poses.all = ['dining', 'kitchen', 'laundry'].map((name) => {
  const [, x, z, tx, tz, p] = poses[name][0]
  return [name[0].toUpperCase() + name.slice(1), rooms[name].x + x, z, rooms[name].x + tx, tz, p]
})
const titles = { all: 'All rooms', dining: 'Dining room', kitchen: 'Kitchen', laundry: 'Laundry room' }
let focus,
  cart = true,
  wallIndex = 0
function selectRoom(name) {
  focus = name
  pose = 0
  wallIndex = 0
  const walls = name === 'kitchen' || name === 'laundry'
  $('[data-mode="wall"]').hidden = !walls
  if (!walls && mode === 'wall') mode = 'orbit'
  $('#elevations').replaceChildren(
    ...(name === 'kitchen' ? ['Sink wall', 'Range wall'] : ['Machines', 'Pantry']).map((label, i) => {
      const b = document.createElement('button')
      b.textContent = label
      b.dataset.wall = i
      b.onclick = () => {
        wallIndex = i
        changeMode('wall')
      }
      return b
    }),
  )
  const { w, d } = rooms[focus]
  $('h1').textContent = titles[name]
  $('#size').textContent =
    name === 'all'
      ? 'Existing layout · Estimated dimensions'
      : 'Approx. ' + w.toFixed(2) + ' × ' + d.toFixed(2) + ' m' + (name === 'laundry' ? ' · L-shaped' : '')
  for (const b of all('[data-room]')) b.setAttribute('aria-pressed', b.dataset.room === focus)
  $('#island').hidden = $('#islandGap').hidden = ['dining', 'laundry'].includes(name)
  $('#views').replaceChildren(
    ...poses[name].map(([label], i) => {
      const b = document.createElement('button')
      b.textContent = label
      b.dataset.pose = i
      b.onclick = () => setPose(i)
      return b
    }),
  )
  $('#tip').textContent =
    'Drag to rotate · ' +
    (touch ? 'Pinch' : 'Scroll') +
    ' to zoom' +
    (name === 'dining' ? '' : ' · ' + (touch ? 'Tap' : 'Click') + ' for sizes')
  home()
  changeMode(mode)
}
let mode = 'orbit',
  pose = 0
let azimuth, elevation, zoom, heading, pitch, destination
let frame = 0,
  previous = 0
const keys = new Set()
function home() {
  inspect(null)
  azimuth = { kitchen: 0.584, laundry: -0.833, all: 0.37, dining: 0.55 }[focus]
  elevation = { kitchen: 0.76, laundry: 0.69, all: 0.85, dining: 0.605 }[focus]
  zoom = 1
  invalidate()
}
function setPose(n) {
  pose = n
  destination = null
  const [, x, z, tx, tz, p] = poses[focus][n]
  view.position.set(x + rooms[focus].x, 1.54, z)
  heading = Math.atan2(tx - x, z - tz)
  pitch = p
  updatePose()
  invalidate()
}
function updatePose() {
  for (const button of all('[data-pose]'))
    button.setAttribute('aria-pressed', Number(button.dataset.pose) === pose)
}
function changeMode(next) {
  inspect(null)
  mode = next
  keys.clear()
  destination = null
  $('#app').className = mode
  for (const button of all('[data-mode]')) button.setAttribute('aria-pressed', button.dataset.mode === mode)
  $('#views').hidden = $('#viewNote').hidden = mode !== 'inside'
  $('#plan').toggleAttribute('hidden', mode !== 'plan' && mode !== 'wall')
  $('#elevations').hidden = mode !== 'wall'
  for (const button of all('[data-wall]'))
    button.setAttribute('aria-pressed', Number(button.dataset.wall) === wallIndex)
  if (mode === 'inside') setPose(pose < 0 ? 0 : pose)
  canvas.focus({ preventScroll: true })
  invalidate()
}
function positionCamera() {
  const w = innerWidth,
    h = innerHeight,
    ar = w / h
  const compact = w <= 740,
    short = h <= 510
  const plan = mode === 'plan'
  const padX = plan ? (compact ? 44 : 88) : w < 850 ? 10 : 36
  const top = short ? 56 : w <= 687 ? 191 : w <= 935 ? 129 : 94
  const bottom = short ? 49 : plan ? 34 : compact ? 117 : 78
  if (mode === 'wall') return showElevation($('#plan'), camera, focus, wallIndex, top, short ? 53 : 87)
  const { x: x0, w: W, d: D } = rooms[focus]
  const az = plan ? 0 : azimuth,
    el = plan ? Math.PI / 2 : elevation
  const hor = V(Math.cos(az), 0, -Math.sin(az))
  const up = V(-Math.sin(el) * Math.sin(az), Math.cos(el), -Math.sin(el) * Math.cos(az))
  const dir = V(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el))
  // Fit the actual cutaway silhouette, including the exposed wall tops.
  const corners = []
  for (const x of [x0 - 0.125, x0 + W + 0.125])
    for (const z of [-0.125, D + 0.125]) {
      const far = (x - x0) * dir.x < 0 || z * dir.z < 0
      corners.push(V(x, -0.18, z), V(x, far ? H : 0.13, z))
    }
  const range = (axis) => {
    const p = corners.map((v) => axis.dot(v))
    return [Math.min(...p), Math.max(...p)]
  }
  const [left, right] = range(hor),
    [lo, hi] = range(up)
  const fit = Math.min(
    (w - padX * 2) / (right - left),
    Math.max(140, h - top - bottom - (plan ? 76 : 0)) / (hi - lo),
  )
  const scale = fit * (plan ? 1 : 0.966 * zoom)
  camera.top = h / (2 * scale)
  camera.bottom = -camera.top
  camera.right = camera.top * ar
  camera.left = -camera.right
  const center = V(x0 + W / 2, 1, D / 2)
  center.addScaledVector(hor, (left + right) / 2 - hor.dot(center) + (plan ? -12 / scale : 0))
  center.addScaledVector(up, (hi + lo) / 2 - up.dot(center) + ((top - bottom) / 2 + (plan ? 16 : 0)) / scale)
  camera.position.copy(center).addScaledVector(dir, 13)
  camera.up.copy(up)
  camera.lookAt(center)
  camera.updateProjectionMatrix()
  if (plan) annotate($('#plan'), camera, focus, cart)
}

function move(x, z) {
  const p = view.position
  if (walkable(x, p.z, cart)) p.x = x
  if (walkable(p.x, z, cart)) p.z = z
}
function walk(dt) {
  const down = (c) => Number(keys.has(c))
  const forward = down('w') + down('arrowup') - down('s') - down('arrowdown')
  const across = down('d') - down('a')
  heading += (down('arrowright') - down('arrowleft')) * dt * 1.6
  const { x, z } = view.position
  let dx = 0,
    dz = 0
  if (keys.size) {
    dx = forward * Math.sin(heading) + across * Math.cos(heading)
    dz = -forward * Math.cos(heading) + across * Math.sin(heading)
    destination = null
  } else if (destination) {
    dx = destination.x - x
    dz = destination.z - z
  }
  const dist = Math.hypot(dx, dz)
  if (dist > 0.01) {
    const step = Math.min(1, (dt * 1.63) / dist)
    move(x + dx * step, z + dz * step)
    if (Math.hypot(view.position.x - x, view.position.z - z) < 0.0001) destination = null
  } else destination = null
  return Boolean(keys.size || destination)
}
function render(now) {
  frame = 0
  const dt = clamp((now - previous) / 1000, 0.001, 0.04)
  previous = now
  if (mode === 'inside') {
    if (walk(dt)) invalidate()
    view.rotation.set(pitch, -heading, 0, 'YXZ')
  } else positionCamera()
  if (!shadows[focus]) shadows[focus] = studioShadow(focus)
  for (const name in shadows) shadows[name].visible = mode === 'orbit' && name === focus
  thresholds.visible = mode === 'inside'
  const active = mode === 'inside' ? view : camera
  room.show(mode, active.position, focus, cart, wallIndex)
  renderer.setClearColor(mode === 'inside' ? 0xf0ede3 : 0xffffff, mode === 'inside' ? 1 : 0)
  renderer.render(scene, active)
  status.hidden = true
}
function invalidate() {
  if (!frame) frame = requestAnimationFrame(render)
}
function resize() {
  renderer.setSize(innerWidth, innerHeight, false)
  view.aspect = innerWidth / innerHeight
  view.fov = innerWidth < innerHeight ? 93 : 71
  view.updateProjectionMatrix()
  invalidate()
}
function zoomBy(s) {
  zoom = clamp(zoom * s, 0.63, 3)
  invalidate()
}
function freeLook() {
  if (pose !== -1) {
    pose = -1
    updatePose()
  }
  destination = null
}
function toFloor(x, y) {
  const ray = new T.Raycaster()
  ray.setFromCamera(new T.Vector2((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2), view)
  const point = ray.ray.intersectPlane(new T.Plane(V(0, 1, 0), 0), V())
  if (point) {
    freeLook()
    destination = point
    invalidate()
  }
}
let highlighted = []
function inspect(part) {
  for (const [mesh, original] of highlighted) {
    mesh.material.dispose()
    mesh.material = original
  }
  highlighted = []
  $('#inspect').hidden = !part
  if (part) {
    const { part: name, width, depth, height, detail } = part.userData
    $('#part').textContent = name
    const cm = (n) => Math.round(n * 100)
    $('#dimensions').textContent = '≈ ' + cm(width) + ' W × ' + cm(depth) + ' D × ' + cm(height) + ' H cm'
    $('#detail').textContent = detail
    $('#detail').hidden = !detail
    part.traverseVisible((o) => {
      if (!o.isMesh) return
      highlighted.push([o, o.material])
      o.material = o.material.clone()
      o.material.color.multiply(new T.Color(0x89c6af))
      o.material.emissive.setHex(0x103528)
    })
  }
  invalidate()
}
function pick(x, y) {
  const ray = new T.Raycaster()
  ray.setFromCamera(new T.Vector2((2 * x) / innerWidth - 1, 1 - (2 * y) / innerHeight), camera)
  const visible = []
  room.root.traverseVisible((o) => {
    if (o.isMesh) visible.push(o)
  })
  let hit = ray.intersectObjects(visible, false)[0]?.object
  while (hit && !hit.userData.part) hit = hit.parent
  inspect(hit)
}
let pointers = new Map(),
  drag = 0
function gap() {
  const [a, b] = [...pointers.values()]
  return Math.hypot(a.x - b.x, a.y - b.y)
}
canvas.onpointerdown = (e) => {
  if (mode === 'plan' || mode === 'wall') return
  canvas.setPointerCapture(e.pointerId)
  if (!pointers.size) drag = 0
  pointers.set(e.pointerId, { x: e.clientX, y: e.clientY })
}
canvas.onpointermove = (e) => {
  const old = pointers.get(e.pointerId)
  if (!old || mode === 'plan') return
  const x = e.clientX,
    y = e.clientY
  const dx = x - old.x,
    dy = y - old.y
  const pinch = pointers.size === 2 ? gap() : 0
  pointers.set(e.pointerId, { x, y })
  drag += Math.abs(dx) + Math.abs(dy)
  if (pinch) {
    if (mode === 'orbit') zoomBy(gap() / pinch)
    drag = 100
    return
  }
  if (mode === 'orbit') {
    azimuth -= dx * 0.0065
    elevation = clamp(elevation + dy * 0.006, 0.12, 1.53)
  } else if (drag > 3) {
    freeLook()
    heading -= dx * 0.0042
    pitch = clamp(pitch + dy * 0.0042, -1.38, 1.38)
  }
  invalidate()
}
canvas.onpointerup = (e) => {
  if (mode === 'orbit' && pointers.has(e.pointerId) && drag < 5) pick(e.clientX, e.clientY)
  if (mode === 'inside' && pointers.has(e.pointerId) && drag < 5) toFloor(e.clientX, e.clientY)
  pointers.delete(e.pointerId)
}
canvas.onpointercancel = canvas.onlostpointercapture = (e) => pointers.delete(e.pointerId)
canvas.addEventListener(
  'wheel',
  (e) => {
    e.preventDefault()
    if (mode === 'orbit') zoomBy(Math.exp(-e.deltaY * 0.001))
  },
  { passive: false },
)
window.onkeydown = (e) => {
  const key = e.key.toLowerCase()
  if (e.metaKey || e.ctrlKey || e.altKey) return
  if (key === 'escape') {
    changeMode('orbit')
    home()
  }
  if (
    mode === 'inside' &&
    ['w', 'a', 's', 'd', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'].includes(key)
  ) {
    e.preventDefault()
    freeLook()
    keys.add(key)
    invalidate()
  }
}
window.onkeyup = (e) => keys.delete(e.key.toLowerCase())
window.onblur = () => {
  keys.clear()
  pointers.clear()
}
window.onresize = resize
for (const button of all('[data-mode]')) button.onclick = () => changeMode(button.dataset.mode)
for (const b of all('[data-room]')) b.onclick = () => selectRoom(b.dataset.room)
$('#inspect button').onclick = () => inspect(null)
$('#island').onclick = () => {
  cart = !cart
  $('#island').setAttribute('aria-pressed', cart)
  inspect(null)
}
$('#in').onclick = () => zoomBy(1.18)
$('#out').onclick = () => zoomBy(1 / 1.18)
$('#reset').onclick = home
if (touch) {
  $('#viewNote').textContent = 'Drag to look around · Tap the floor to move'
}

// Export from the same geometry as the viewer. Open ceiling and all
// complete walls make the room easy to inspect in external viewers.
async function exportGLB() {
  const copy = room.root.clone()
  copy.traverse((o) => {
    o.visible = !o.userData.preview && !o.name.endsWith('• cut') && !o.name.startsWith('Ceiling')
  })
  // glTF vertex colors must be in [0, 1]. Keep the viewer's extra
  // headroom for window light separate from the portable color data.
  copy.traverseVisible((o) => {
    if (!o.isMesh) return
    const geo = (o.geometry = o.geometry.clone())
    if (!o.material.map && !o.material.emissiveMap) geo.deleteAttribute('uv')
    const color = geo.getAttribute('color')
    if (color) {
      const data = Uint8Array.from(color.array, (c) => Math.round(clamp(c, 0, 1) * 255))
      geo.setAttribute('color', new T.Uint8BufferAttribute(data, 3, true))
    }
  })
  const bytes = await new GLTFExporter().parseAsync(copy, { binary: true, onlyVisible: true })
  const url = URL.createObjectURL(new Blob([bytes], { type: 'model/gltf-binary' }))
  const a = document.createElement('a')
  a.href = url
  a.download = 'room.glb'
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 5000)
}
resize()
const initial = new URLSearchParams(location.search).get('room')
selectRoom(Object.hasOwn(rooms, initial) ? initial : 'kitchen')
function openView() {
  const requested = location.hash.slice(1)
  if (requested === 'export') {
    inspect(null)
    room.show('inside', view.position, 'all', true, 0)
    exportGLB()
    invalidate()
    return
  }
  const walls = requested === 'wall' && !$('[data-mode="wall"]').hidden
  changeMode(['plan', 'inside'].includes(requested) || walls ? requested : 'orbit')
}
window.onhashchange = openView
openView()
