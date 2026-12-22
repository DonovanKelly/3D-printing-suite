import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'

const $ = sel => document.querySelector(sel)
const buttons = sel => Array.from(document.querySelectorAll(sel))
const unpack = s => Uint8Array.from(atob(s), v => v.charCodeAt(0))
const variants = buttons('[data-part]')
const views = buttons('[data-view]')
const info = {Short:'Short rounded edge', Paddle:'Grooves and a curved lip', Loop:'17.8 × 15 mm opening'}
const box = $('main')
const range = $('input[type="range"]')
const contrast = $('#contrast')

async function show () {
  const bytes = new Blob([unpack($('#data').textContent)])
  const {parts, hinge, pivot, flex, seam, arms} = await new Response(bytes.stream().pipeThrough(new DecompressionStream('gzip'))).json()
  const scene = new T.Scene()
  const camera = new T.OrthographicCamera(-1,1,1,-1,1,1800)
  camera.up.set(0,0,1)
  const renderer = new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true})
  renderer.setPixelRatio(Math.min(devicePixelRatio,2))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFSoftShadowMap
  renderer.shadowMap.autoUpdate = false
  const orbit = new OrbitControls(camera,renderer.domElement)
  orbit.enablePan = false
  orbit.minZoom = .35
  orbit.maxZoom = 6

  const colors = {shell:contrast?0xf2e3cd:0xead9c4,latch:0x379685,handle:0x70ad9d,metal:0xa6a5a0,
    wall:0x92694c,floor:0xa27c58}
  const recesses = []
  const lid = new T.Group()
  const latch = new T.Group()
  const flaps = new Map()
  const v = a => new T.Vector3(...a)
  scene.add(lid)
  lid.position.copy(v(hinge))
  lid.add(latch)
  latch.position.copy(v(pivot)).sub(v(hinge))

  for (const [name,kind,xyz,n,tri] of parts) {
    const g = new T.BufferGeometry()
    const pos = new T.BufferAttribute(new Float32Array(unpack(xyz).buffer),3)
    g.setAttribute('position',pos)
    g.setAttribute('normal',new T.BufferAttribute(new Float32Array(unpack(n).buffer),3))
    g.setIndex(new T.BufferAttribute(new Uint32Array(unpack(tri).buffer),1))
    const body = new T.Mesh(g,new T.MeshStandardMaterial({
      color:colors[kind], roughness:kind==='metal'?.32:.72,metalness:kind==='metal'?.52:0
    }))
    body.castShadow = body.receiveShadow = true
    if(kind==='wall' || kind==='floor') recesses.push([body.material,kind])
    if (name in arms) {
      const free = []
      for(let i=0;i<pos.count;i++) {
        const x=pos.getX(i), h=pos.getZ(i)-seam
        if(Math.abs(x)>4.09 && Math.abs(x)<4.11+arms[name] && h> -15.1 && h<4.8) {
          const q=(4.8-h)/19.85
          free.push([i,x,Math.sign(x)*q*q*(3-q)/2])
        }
      }
      body.position.copy(v(pivot)).negate()
      flaps.set(name,{body,free,pos})
      latch.add(body)
    } else if (name==='lid') {
      body.position.copy(v(hinge)).negate()
      lid.add(body)
    } else scene.add(body)
  }
  const key = new T.DirectionalLight(0xfff9ef,2.05)
  key.castShadow = true
  key.shadow.mapSize.set(2048,2048)
  key.shadow.normalBias = .041
  key.shadow.bias = -.00006
  const fill = new T.DirectionalLight(0xf6faff,.83)
  fill.position.set(260,-260,90)
  const rim = new T.DirectionalLight(0xfffff8,1.55)
  rim.position.set(130,170,280)
  scene.add(key,key.target,fill,rim,new T.HemisphereLight(0xfaFCff,0xf3deca,1.12))
  const draw = () => renderer.render(scene,camera)
  if(contrast) {
    const bounce = new T.DirectionalLight(0xfff6ed,.87)
    bounce.position.set(80,50,-320)
    scene.add(bounce)
    contrast.onchange=()=>{
      for(const [material,kind] of recesses) material.color.set(contrast.checked?colors[kind]:colors.shell)
      draw()
    }
  }
  box.replaceChildren(renderer.domElement)

  let current='Paddle', mode=variants.length?'detail':'case', angle=0, lidAngle=0, busy=false
  const requested = location.hash.slice(1)
  if (views.some(b=>b.dataset.view===requested)) mode=requested
  // Target, camera offset and minimum visible width and height in mm.
  const presets = {
    case:[[0,-9,65],[230,-554,214],contrast?201:223,contrast?208:235],
    open:[[0,58,102],[415,-365,380],355,302],
    side:[[0,-83,63],[620,-135,72],90,90],
    detail:[[0,-71,58],[190,-600,141],82,82],
    back:[[0,0,seam],[0,600,35],185,165],
    engraving:[[0,54,104],[0,600,40],144,79],
    top:[[0,0,seam],[0,-.01,600],188,173],
    base:[[0,0,seam],[0,-.01,-600],188,173]
  }
  function preset () { return presets[lidAngle?'open':mode] }
  function resize () {
    const w=box.clientWidth,h=box.clientHeight
    if(!w || !h) return
    const [,,width,height]=preset()
    const unit=Math.max(width/w,height/h)
    renderer.setSize(w,h,false)
    Object.assign(camera,{left:-w*unit/2,right:w*unit/2,top:h*unit/2,bottom:-h*unit/2})
    camera.updateProjectionMatrix()
    draw()
  }
  function focus (id) {
    mode=id
    const [target,offset] = preset()
    orbit.target.copy(v(target))
    camera.position.copy(v(target)).add(v(offset))
    camera.zoom=1
    const extent=lidAngle?258:mode==='detail'||mode==='side'?87:135
    Object.assign(key.shadow.camera,{left:-extent,right:extent,bottom:-extent,top:extent,near:140,far:830})
    key.shadow.camera.updateProjectionMatrix()
    key.target.position.copy(orbit.target)
    const light=mode==='base'?[-205,-240,-367]
      :mode==='back'||mode==='engraving'?[205,240,367]:[-205,-240,367]
    key.position.copy(orbit.target).add(v(light))
    renderer.shadowMap.needsUpdate=true
    for(const b of views) b.setAttribute('aria-pressed',String(b.dataset.view===mode))
    orbit.update()
    resize()
  }
  function pose () {
    const {free,pos}=flaps.get(current)
    const i=Math.round(8*angle)
    const d=flex[i] || 0
    for(const [j,x,k] of free) pos.setX(j,x+k*d)
    pos.needsUpdate=true
    latch.rotation.x = -angle*Math.PI/180
    lid.rotation.x = -lidAngle*Math.PI/180
    range.value=angle
    $('output').textContent=Math.round(angle)+'°'
    $('#pull').textContent=angle>0 ? 'Press closed' : 'Pull tab'
    $('#lid').textContent=lidAngle>0 ? 'Close lid' : 'Open lid'
    renderer.shadowMap.needsUpdate=true
    draw()
  }
  function select (name) {
    current=name
    for(const [key,{body}] of flaps) body.visible = name===key
    for(const b of variants) b.setAttribute('aria-pressed',String(name===b.dataset.part))
    if($('#detail')) {
      $('#detail b').textContent=info[name]
      $('#detail span').textContent=arms[name].toFixed(2)+' mm spring arms'
    }
    pose()
  }
  function controls () {
    range.disabled = $('#pull').disabled = busy || lidAngle>0
    $('#lid').disabled=busy
    for(const b of views) b.disabled=busy || (lidAngle>0 && b.dataset.view!=='case')
  }
  async function move (from,to,ms,update) {
    if(from===to) return
    if(matchMedia('(prefers-reduced-motion: reduce)').matches) ms=1
    let start
    await new Promise(resolve => {
      function frame (t) {
        start ??= t
        const u=Math.min(1,(t-start)/ms)
        update(from+(to-from)*(.5-.5*Math.cos(u*Math.PI)))
        pose()
        if (u<1) requestAnimationFrame(frame)
        else resolve()
      }
      requestAnimationFrame(frame)
    })
  }
  async function action (openLid) {
    if(busy) return
    busy=true
    controls()
    if (!lidAngle && !['case','detail','side'].includes(mode)) focus(openLid?'case':'detail')
    if(openLid && lidAngle>0) {
      await move(lidAngle,0,1400,a=>lidAngle=a)
      focus('case')
    } else {
      const target = openLid || angle===0 ? 85 : 0
      await move(angle,target,1400,a=>angle=a)
      if(openLid) {
        lidAngle=.001
        focus('case')
        await move(lidAngle,135,1700,a=>lidAngle=a)
      }
    }
    busy=false
    controls()
  }
  range.oninput=()=>{
    if(!['case','detail','side'].includes(mode)) focus('detail')
    angle=+range.value
    pose()
  }
  for(const b of variants) b.onclick=()=>select(b.dataset.part)
  for(const b of views) b.onclick=()=>focus(b.dataset.view)
  $('#pull').onclick=()=>action(false)
  $('#lid').onclick=()=>action(true)
  orbit.addEventListener('change',draw)
  focus(mode)
  select(current)
  new ResizeObserver(resize).observe(box)
  document.body.dataset.ready='true'
}

show().catch(e=>{
  console.error(e)
  box.textContent='Open this file in a browser with WebGL 2 enabled.'
})
