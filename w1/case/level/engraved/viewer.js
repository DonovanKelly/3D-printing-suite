import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'

const $ = s => document.querySelector(s)
const designs = [...document.querySelectorAll('[data-design]')]
const views = [...document.querySelectorAll('[data-view]')]
const unpack = s => Uint8Array.from(atob(s), c => c.charCodeAt(0))

async function show() {
  const blob = new Blob([unpack($('#data').textContent)])
  const rows = await new Response(blob.stream().pipeThrough(new DecompressionStream('gzip'))).json()
  const scene = new THREE.Scene()
  const box = $('main')
  const camera = new THREE.OrthographicCamera(-120,120,120,-120,1,1600)
  camera.up.set(0,0,1)
  const renderer = new THREE.WebGLRenderer({ antialias:true, alpha:true, preserveDrawingBuffer:true })
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFSoftShadowMap
  renderer.shadowMap.autoUpdate = false
  const control = new OrbitControls(camera, renderer.domElement)
  control.enablePan = false
  control.minZoom = .48
  control.maxZoom = 5
  const lids = new Map(designs.map(b => [b.dataset.design, new THREE.Group()]))
  scene.add(...lids.values())
  const colors = {shell:0xefdcc5, accent:0x86bfb1, metal:0x9f9c94, wall:0x997050, floor:0xa47b58}
  const material = Object.fromEntries(Object.entries(colors).map(([kind,color]) => [kind,
    new THREE.MeshStandardMaterial({color, roughness:kind==='metal' ? .35 : .74, metalness:kind==='metal' ? .55 : 0})
  ]))
  for (const [name,kind,positions,normals,faces] of rows) {
    const g = new THREE.BufferGeometry()
    for (const [attr,v] of [['position',positions],['normal',normals]]) {
      g.setAttribute(attr, new THREE.BufferAttribute(new Float32Array(unpack(v).buffer),3))
    }
    g.setIndex(new THREE.BufferAttribute(new Uint32Array(unpack(faces).buffer),1))
    const obj = new THREE.Mesh(g, material[kind])
    obj.castShadow = obj.receiveShadow = true
    const parent = lids.get(name) || scene
    parent.add(obj)
  }
  const key = new THREE.DirectionalLight(0xfff9ee, 2.18)
  key.position.set(204,296,466)
  key.target.position.set(0,34,84)
  key.castShadow = true
  Object.assign(key.shadow.camera,{near:280,far:780,left:-127,right:127,bottom:-123,top:123})
  key.shadow.mapSize.set(3072,3072)
  key.shadow.normalBias = .037
  key.shadow.bias = -.000045
  const rim = new THREE.DirectionalLight(0xfffaf3,1.45)
  rim.position.set(-270,-330,160)
  const fill = new THREE.DirectionalLight(0xf0f8ff,.58)
  fill.position.set(-260,132,55)
  scene.add(key,key.target,rim,fill,new THREE.HemisphereLight(0xf8fafc,0xe9daca,1.02))
  $('#status').remove()
  box.appendChild(renderer.domElement)

  let view = 'detail'
  function draw() {
    renderer.render(scene,camera)
  }
  function select(id) {
    for (const [name,group] of lids) group.visible = name === id
    for (const button of designs) button.setAttribute('aria-pressed', String(button.dataset.design === id))
    $('#project').href = 'W1-P1S-' + id + '.3mf'
    $('#project span').textContent = id + ' · P1S 3MF'
    renderer.shadowMap.needsUpdate = true
  }
  function focus(mode) {
    view = mode
    for (const button of views) button.setAttribute('aria-pressed', String(button.dataset.view === mode))
    camera.zoom = 1
    if (mode === 'detail') {
      control.target.set(0,54,103)
      camera.position.set(0,598,146)
    } else {
      control.target.set(0,0,69)
      camera.position.set(218,530,232)
    }
    resize()
    control.update()
  }
  function resize() {
    const w = box.clientWidth, h = box.clientHeight
    if (!w || !h) return
    renderer.setSize(w,h,false)
    const scale = view === 'detail' ? Math.max(145/w,81/h) : Math.max(218/w,219/h)
    camera.right = w*scale/2
    camera.left = -camera.right
    camera.top = h*scale/2
    camera.bottom = -camera.top
    camera.updateProjectionMatrix()
    draw()
  }
  function contrast() {
    for (const kind of ['wall','floor']) material[kind].color.set($('#contrast').checked ? colors[kind] : colors.shell)
    draw()
  }
  for (const b of designs) b.onclick = () => {
    select(b.dataset.design)
    history.replaceState(null,'','#'+b.dataset.design)
    draw()
  }
  for (const b of views) b.onclick = () => focus(b.dataset.view)
  $('#reset').onclick = () => focus(view)
  $('#contrast').onchange = contrast
  select(lids.has(location.hash.slice(1)) ? location.hash.slice(1) : 'Wildflowers')
  control.addEventListener('change', draw)
  focus('detail')
  new ResizeObserver(resize).observe(box)
  document.body.dataset.ready = 'true'
}

show().catch(error => {
  console.error(error)
  $('#status').textContent = 'This preview requires a browser with WebGL 2.'
})
