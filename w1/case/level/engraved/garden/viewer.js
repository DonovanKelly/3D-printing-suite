import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'

const $ = s => document.querySelector(s)
const views = [...document.querySelectorAll('nav button')]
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
  control.minZoom = .45
  control.maxZoom = 5

  const colors = {shell:0xf2e3cd, accent:0x7bb6a3, metal:0x9f9c94, wall:0x92694c, floor:0xa27c58}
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
    scene.add(obj)
  }
  const key = new THREE.DirectionalLight(0xfff9ed,2.12)
  key.position.set(248,-296,475)
  key.target.position.set(0,0,71)
  key.castShadow = true
  Object.assign(key.shadow.camera,{near:305,far:810,left:-124,right:124,bottom:-128,top:128})
  key.shadow.mapSize.set(3072,3072)
  key.shadow.normalBias = .045
  key.shadow.bias = -.00005
  const rim = new THREE.DirectionalLight(0xfffcf5,1.72)
  rim.position.set(-175,335,213)
  const fill = new THREE.DirectionalLight(0xe6f2ff,.61)
  fill.position.set(-310,-155,32)
  const bounce = new THREE.DirectionalLight(0xfff6ed,.94)
  bounce.position.set(80,50,-320)
  scene.add(key,key.target,rim,fill,bounce,new THREE.HemisphereLight(0xf8fafc,0xf4e2c9,1.08))
  renderer.shadowMap.needsUpdate = true
  $('#status').remove()
  box.appendChild(renderer.domElement)
  const presets = {
    Overview:[264,-530,204,194,200],
    Front:[0,-600,35,185,164],
    Right:[600,0,32,174,164],
    Back:[0,600,35,185,164],
    Left:[-600,0,32,174,164],
    Top:[0,-.01,600,185,173],
    Base:[0,-.01,-600,185,173],
    Contact:[0,600,40,148,87]
  }
  let view, spinning = false, last = 0
  function draw(){
    renderer.render(scene,camera)
  }
  function resize(){
    const w=box.clientWidth,h=box.clientHeight
    if (!w || !h) return
    renderer.setSize(w,h,false)
    const dims=presets[view]
    const scale=Math.max(dims[3]/w,dims[4]/h)
    camera.right=w*scale/2
    camera.left=-camera.right
    camera.top=h*scale/2
    camera.bottom=-camera.top
    camera.updateProjectionMatrix()
    draw()
  }
  function spin(active){
    spinning=active
    $('#spin').setAttribute('aria-pressed',String(active))
    $('#spin').title=active?'Stop rotation':'Spin the case'
    $('#spin').setAttribute('aria-label',$('#spin').title)
    last=performance.now()
    renderer.setAnimationLoop(active ? tick : null)
  }
  function tick(time){
    const angle=Math.min(.05,(time-last)/1000)*.39
    last=time
    camera.position.sub(control.target).applyAxisAngle(camera.up,angle).add(control.target)
    control.update()
  }
  function focus(name){
    if (spinning) spin(false)
    view=name
    views.forEach(b=>b.setAttribute('aria-pressed',String(b.textContent===name)))
    camera.zoom=1
    const [x,y,z]=presets[view]
    if (view==='Contact') control.target.set(0,54,103)
    else control.target.set(0,0,71.35)
    camera.position.set(x,y,z).add(control.target)
    control.update()
    resize()
  }
  function contrast(){
    for (const kind of ['wall','floor']) {
      material[kind].color.set($('#contrast').checked ? colors[kind] : colors.shell)
    }
    draw()
  }
  for(const b of views) b.onclick=()=>{
    focus(b.textContent)
    history.replaceState(null,'','#'+view)
  }
  $('#spin').onclick=()=>{
    if (['Top','Base','Contact'].includes(view)) focus('Overview')
    spin(!spinning)
  }
  $('#contrast').onchange=contrast
  const initial=location.hash.slice(1)
  focus(Object.hasOwn(presets,initial) ? initial : 'Overview')
  control.addEventListener('change',draw)
  control.addEventListener('start',()=>{if(spinning)spin(false)})
  new ResizeObserver(resize).observe(box)
  document.body.dataset.ready='true'
}

show().catch(error=>{
  console.error(error)
  if ($('#status')) $('#status').textContent='This preview requires a browser with WebGL 2.'
})
