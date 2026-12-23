import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { makeBook } from './book.js'
import { framing } from './fit.js'
import model from '../stand.glb'

const $ = (selector) => document.querySelector(selector)
const inputs = [...document.querySelectorAll('input')]
const inch = 25.4
const value = (n) => +n.toFixed(2)
let settings, fit, updateScene
function update() {
  settings = Object.fromEntries(inputs.map((input) => [input.id, input.valueAsNumber]))
  for (const input of inputs) {
    $('output[for=' + input.id + ']').value = input.value + ' in'
  }
  fit = framing(settings)
  const { gap, frameWidth, frameDepth, border, suggested } = fit
  $('#gap').textContent = value(gap) + ' in'
  $('#gap').classList.toggle('small', gap < 15)
  $('#frame').textContent = 'Estimated frame · ' + value(frameWidth) + ' × ' + value(frameDepth) + ' in'
  $('#feedback').textContent =
    border < 0
      ? 'Part of the book falls outside the image.'
      : 'Smallest border around the book is about ' + value(border) + ' in.'
  if (suggested > 21) $('#feedback').textContent += ' Use a wider view or scan one page at a time.'
  const match = suggested === settings.stop
  $('#apply').disabled = match || suggested > 21
  $('#apply').textContent =
    suggested > 21
      ? 'Requires more than 21 in'
      : match
        ? 'At the suggested height'
        : 'Set lens to ' + suggested + ' in'
  updateScene?.()
}

inputs.forEach((input) => input.addEventListener('input', update))
$('#apply').onclick = () => {
  $('#stop').value = fit.suggested
  update()
}
update()

function postScale() {
  // The moving collar covers the pin hole. Read the scale at its bottom edge.
  const strip = document.createElement('canvas')
  strip.width = 180
  strip.height = 2540
  const ctx = strip.getContext('2d')
  ctx.fillStyle = '#13282d'
  ctx.textAlign = 'center'
  ctx.font = 'bold 88px sans-serif'
  for (let i = 0; i < 10; i++) {
    ctx.fillRect(0, 25 + i * 254, 180, 9)
    ctx.fillText(String(21 - i), 90, 209 + i * 254)
  }
  const map = new T.CanvasTexture(strip)
  map.colorSpace = T.SRGBColorSpace
  map.anisotropy = 4
  const scale = new T.Mesh(
    new T.PlaneGeometry(18, 254),
    new T.MeshBasicMaterial({ map, transparent: true }),
  )
  scale.position.set(82, 21 * inch - 69 + 2.5 - 127, -247.4)
  return scale
}

async function start() {
  const canvas = $('canvas')
  const renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: false })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFSoftShadowMap
  const scene = new T.Scene()
  scene.background = new T.Color(0xf1f3f1)
  const camera = new T.OrthographicCamera(-1, 1, 1, -1, 1, 5000)
  const controls = new OrbitControls(camera, canvas)
  controls.enablePan = false
  controls.minZoom = 0.6
  controls.maxZoom = 4
  controls.maxPolarAngle = Math.PI * 0.84
  scene.add(new T.HemisphereLight(0xfffdf6, 0xdce9eb, 1.48))
  const key = new T.DirectionalLight(0xfffaf2, 1.58)
  key.position.set(-910, 880, 220)
  key.castShadow = true
  key.shadow.mapSize.set(2048, 2048)
  Object.assign(key.shadow.camera, {
    left: -650,
    right: 650,
    top: 830,
    bottom: -470,
    near: 100,
    far: 2400,
  })
  key.shadow.bias = -0.00016
  key.shadow.normalBias = 0.7
  key.shadow.radius = 3
  scene.add(key)
  const rim = new T.DirectionalLight(0xdaf4ff, 1.19)
  rim.position.set(360, 450, -550)
  scene.add(rim)
  const ground = new T.Mesh(new T.PlaneGeometry(5000, 5000), new T.ShadowMaterial({ opacity: 0.08 }))
  ground.rotation.x = -Math.PI / 2
  ground.position.y = -0.15
  ground.receiveShadow = true
  scene.add(ground)

  const buffer = Uint8Array.from(atob(model), (c) => c.charCodeAt(0)).buffer
  const stand = (await new GLTFLoader().parseAsync(buffer, '')).scene
  const moving = new T.Group()
  scene.add(stand, moving, postScale())
  stand.scale.setScalar(1000)
  moving.scale.setScalar(1000)
  for (const obj of stand.children.slice()) {
    if (obj.name.startsWith('lift_') || obj.name.startsWith('phone_')) moving.add(obj)
  }
  scene.traverse((obj) => {
    if (obj.isMesh && obj !== ground) {
      obj.castShadow = obj.receiveShadow = true
      obj.material.flatShading = true
    }
  })
  const { book, size } = makeBook()
  scene.add(book)

  const measure = new T.Group()
  const axis = new T.Line(
    new T.BufferGeometry(),
    new T.LineDashedMaterial({
      color: 0x226461,
      dashSize: 6,
      gapSize: 6,
      depthTest: true,
    }),
  )
  const mark = new T.Mesh(
    new T.RingGeometry(6, 8, 32),
    new T.MeshBasicMaterial({ color: 0x116e6b, side: T.DoubleSide }),
  )
  mark.rotation.x = -Math.PI / 2
  measure.add(axis, mark)
  scene.add(measure)
  const label = $('#distance')
  const hint = $('#hint')
  const lens = new T.PerspectiveCamera(45, 4 / 3, 1, 2100)
  lens.up.set(0, 0, -1)
  const preview = new T.WebGLRenderTarget(384, 288)
  const screen = new T.Mesh(
    new T.PlaneGeometry(0.096, 0.072),
    new T.MeshBasicMaterial({ map: preview.texture }),
  )
  screen.rotation.x = -Math.PI / 2
  screen.position.set(0.054, 0.4489, 0.019)
  moving.add(screen)
  const shutter = new T.Mesh(
    new T.CircleGeometry(0.006, 32),
    new T.MeshBasicMaterial({ color: 0xffffff }),
  )
  shutter.rotation.x = -Math.PI / 2
  shutter.position.set(0.128, 0.4489, 0.019)
  moving.add(shutter)
  const descriptions = {
    stand: 'Drag to rotate · Scroll or pinch to zoom',
    lock: 'Support the empty arm before pulling the lower pin.',
    cradle: 'The corner stop leaves the lenses clear.',
    camera: 'Estimated 4:3 frame · Check your lens calibration',
  }
  let view = 'stand'
  function render() {
    const w = canvas.clientWidth,
      h = canvas.clientHeight
    if (!w || !h) return
    label.hidden = true
    if (view === 'camera') {
      const frameWidth = Math.min(w - 30, ((h - 174) * 4) / 3)
      const frameHeight = (frameWidth * 3) / 4
      const viewport = [(w - frameWidth) / 2, (h - frameHeight) / 2, frameWidth, frameHeight]
      renderer.setScissorTest(false)
      renderer.setClearColor(scene.background)
      renderer.clear()
      renderer.setScissor(...viewport)
      renderer.setViewport(...viewport)
      renderer.setScissorTest(true)
      scene.background.set(0xd1d9d6)
      renderer.render(scene, lens)
      scene.background.set(0xf1f3f1)
      renderer.setScissorTest(false)
      renderer.setViewport(0, 0, w, h)
      return
    }
    renderer.render(scene, camera)
    if (view !== 'stand') return
    const point = new T.Vector3(0, (inch * (settings.stop + settings.page)) / 2, 0).project(camera)
    const x = ((1 + point.x) * w) / 2,
      y = ((1 - point.y) * h) / 2
    if (x > 54 && x < w - 54 && y > 90 && y < h - 60 && Math.abs(controls.getPolarAngle()) > 0.5) {
      label.hidden = false
      label.style.left = x + 'px'
      label.style.top = y + 'px'
    }
  }
  function layout(reset) {
    const w = canvas.clientWidth,
      h = canvas.clientHeight
    const height = settings.stop * inch
    const views = {
      stand: [[0, 302, -65], [0.64, 0.54, 1], 836, 858],
      lock: [[82, height - 20, -245], [-1, 0.42, 0.6], 251, 230],
      cradle: [[62, height - 10, 11], [-0.53, -0.68, 1], 264, 224],
    }
    controls.enabled = view !== 'camera'
    measure.visible = view === 'stand'
    screen.visible = view !== 'camera'
    ground.visible = view !== 'cradle'
    if (view !== 'camera') {
      const [center, dir, sw, sh] = views[view]
      const extent = Math.max((sw * h) / (w * 0.94), (sh * h) / (h - Math.min(130, 0.245 * h)))
      camera.top = extent / 2
      camera.bottom = -camera.top
      camera.right = (camera.top * w) / h
      camera.left = -camera.right
      const shift = new T.Vector3(...center).sub(controls.target)
      controls.target.set(...center)
      if (reset) {
        camera.zoom = 1
        camera.position
          .set(...dir)
          .normalize()
          .multiplyScalar(1500)
          .add(controls.target)
      } else {
        camera.position.add(shift)
      }
      camera.updateProjectionMatrix()
      controls.update()
    }
    render()
  }
  updateScene = () => {
    const { stop, page, width, depth, span } = settings
    moving.position.y = (stop - 17) * inch
    size(width * inch, page * inch, depth * inch)
    const bottom = new T.Vector3(0, page * inch, 0)
    const top = new T.Vector3(0, stop * inch, 0)
    mark.position.copy(bottom)
    axis.geometry.setFromPoints([bottom, top])
    axis.geometry.computeBoundingSphere()
    axis.computeLineDistances()
    label.textContent = value(fit.gap) + ' in'
    lens.position.copy(top)
    lens.lookAt(bottom)
    lens.fov = (2 * Math.atan((span * 0.75) / 24) * 180) / Math.PI
    lens.updateProjectionMatrix()
    screen.visible = measure.visible = false
    scene.background.set(0xd1d9d6)
    renderer.setRenderTarget(preview)
    renderer.render(scene, lens)
    renderer.setRenderTarget(null)
    scene.background.set(0xf1f3f1)
    layout(false)
  }
  for (const button of document.querySelectorAll('#views button')) {
    button.onclick = () => {
      view = button.dataset.view
      for (const other of button.parentElement.children) {
        other.setAttribute('aria-pressed', String(other === button))
      }
      hint.textContent = descriptions[view]
      layout(true)
    }
  }
  controls.addEventListener('change', render)
  renderer.setSize(canvas.clientWidth, canvas.clientHeight, false)
  updateScene()
  layout(true)
  new ResizeObserver(() => {
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false)
    layout(false)
  }).observe(canvas)
}
start().catch((error) => {
  console.error(error)
  $('#fallback').hidden = false
  $('#views').hidden = true
  $('#hint').hidden = true
})
