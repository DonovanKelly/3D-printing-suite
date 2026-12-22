import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
const $ = (s) => document.querySelector(s)
const rad = Math.PI / 180,
  v = (...x) => new T.Vector3(...x)
const tabs = {
  release: 'Lid release',
  balance: 'Balance',
  corner: 'Corner lift',
  twist: 'Twist',
  seat: 'Rim fit',
  latch: 'Latch',
  carry: 'Handle',
}
let mode = Object.hasOwn(tabs, location.hash.slice(1)) ? location.hash.slice(1) : 'release'
const state = {
  count: 0,
  drag: 0,
  start: 0,
  side: 1,
  slack: 0,
  loss: 0,
  alignment: 2,
  shake: 1,
  outward: 0,
  soft: 0,
  load: 2,
}
const unit = (n, d = 2) => Number(n).toFixed(d)
const unpack = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0))
async function start() {
  const stream = new Blob([unpack($('#data').textContent)])
    .stream()
    .pipeThrough(new DecompressionStream('gzip'))
  const [results, rows] = await new Response(stream).json()
  const scene = new T.Scene(),
    stage = $('#stage'),
    camera = new T.OrthographicCamera(-100, 100, 100, -100, 0.5, 1800)
  const renderer = new T.WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true })
  renderer.toneMapping = T.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.06
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFSoftShadowMap
  stage.append(renderer.domElement)
  camera.up.set(0, 0, 1)
  const controls = new OrbitControls(camera, renderer.domElement)
  controls.enablePan = false
  controls.minZoom = 0.45
  controls.maxZoom = 6
  const base = new T.Group(),
    cap = new T.Group(),
    bail = new T.Group(),
    slide = new T.Group()
  scene.add(base)
  base.add(cap, slide)
  cap.add(bail)
  const pumps = [new T.Group(), new T.Group()]
  base.add(...pumps)
  const colors = {
    accent: 0x74bfae,
    shell: 0xf6f1e5,
    metal: 0x989d99,
    shield: 0x97d2c4,
    cup: 0x587876,
    neck: 0x38605c,
    mint: 0x6cbaa9,
    keys: 0x172c2e,
    key: 0xf8f6ec,
  }
  let grip, leaf, lidShell
  for (const [name, mat, pos, nor, fac] of rows) {
    const g = new T.BufferGeometry()
    for (const [key, values] of [
      ['position', pos],
      ['normal', nor],
    ])
      g.setAttribute(key, new T.BufferAttribute(new Float32Array(unpack(values).buffer), 3))
    g.setIndex(new T.BufferAttribute(new Uint32Array(unpack(fac).buffer), 1))
    const obj = new T.Mesh(
      g,
      new T.MeshStandardMaterial({
        color: colors[mat],
        roughness: 0.55,
        metalness: mat === 'metal' ? 0.6 : 0.03,
      }),
    )
    obj.castShadow = obj.receiveShadow = true
    if (name === 'Lid') lidShell = obj
    if (name === 'Handle') {
      grip = g
      bail.add(obj)
    } else if (['Lid', 'Pivot nut', 'Handle pin'].includes(name)) cap.add(obj)
    else if (['Left', 'Right'].includes(name)) pumps[name === 'Left' ? 0 : 1].add(obj)
    else if (['Slide', 'Clamp', 'Slide screw', 'Slide nut'].includes(name)) {
      slide.add(obj)
      if (name === 'Clamp') leaf = g
    } else base.add(obj)
  }
  const original = grip.attributes.position.array.slice(),
    spring = leaf.attributes.position.array.slice()
  const light = new T.DirectionalLight(0xfff7e7, 2.08)
  light.position.set(-240, -350, 475)
  light.castShadow = true
  Object.assign(light.shadow.camera, { near: 10, far: 1250, left: -300, right: 300, top: 290, bottom: -290 })
  light.shadow.mapSize.set(1536, 1536)
  light.shadow.normalBias = 0.22
  light.shadow.bias = -0.00015
  const fill = new T.DirectionalLight(0xedffff, 1.7)
  fill.position.set(200, 280, 235)
  scene.add(light, fill, new T.HemisphereLight(0xf9ffff, 0xe6d3b8, 1.58))
  const table = new T.Mesh(
    new T.PlaneGeometry(1200, 1200),
    new T.ShadowMaterial({ color: 0x5a4e39, opacity: 0.12 }),
  )
  table.position.z = 0.95
  table.receiveShadow = true
  scene.add(table)
  // The side view needs a visible tabletop and a marker at each contact.
  const bench = new T.Mesh(new T.BoxGeometry(182, 400, 4), new T.MeshBasicMaterial({ color: 0x9aafa7 }))
  bench.position.set(0, 90, -1)
  scene.add(bench)
  const spots = [
    [base, -41.6, 1],
    [base, 41.6, 1],
    [cap, 48.2, 141.7],
    [cap, -48.2, 141.7],
  ].map(([part, y, z]) => {
    const dot = new T.Mesh(new T.SphereGeometry(2.4, 24, 16), new T.MeshBasicMaterial())
    scene.add(dot)
    return { dot, part, y, z }
  })
  const mark = new T.ArrowHelper(v(0, 0, 1), v(), 30, 0xc2772c, 8, 4)
  scene.add(mark)
  const tip = new T.Mesh(new T.SphereGeometry(4, 20, 16), new T.MeshBasicMaterial({ color: 0xad5b2c }))
  scene.add(tip)
  const pivot = (obj, center, x, y, z, dx = 0, dy = 0, dz = 0) => {
    const c = v(...center)
    obj.rotation.set(x, y, z)
    obj.position
      .copy(c)
      .sub(c.clone().applyQuaternion(obj.quaternion))
      .add(v(dx, dy, dz))
  }
  const hinge = (a) => pivot(cap, [0, 67.4, 68], -a * rad, 0, 0)
  function bendGrip(nodes, t) {
    const q = grip.attributes.position
    for (let i = 0; i < q.count; i++) {
      const x = original[i * 3],
        y = 8 - original[i * 3 + 1]
      const index =
        y > 36 && Math.abs(x) < 36
          ? 18 + (x / 35.8) * 6
          : (x < 0 ? 0 : 36) -
            Math.sign(x) * Math.min(12, Math.max(0, (y / 36) * 6 + (y > 36 ? ((y - 36) / 5.7) * 6 : 0)))
      const k = Math.min(35, Math.floor(index)),
        f = index - k
      q.setX(i, x + 50 * t * ((1 - f) * nodes[k][2] + f * nodes[k + 1][2]))
      q.setY(i, 8 - y - 50 * t * ((1 - f) * nodes[k][3] + f * nodes[k + 1][3]))
    }
    q.needsUpdate = true
  }
  function flex(pull) {
    const q = leaf.attributes.position
    for (let i = 0; i < q.count; i++) {
      const x = spring[3 * i],
        y = spring[3 * i + 1]
      if (x >= -8.55 || y >= -69.4) continue
      const p = Math.min(1, (-8.55 - x) / 22.25),
        a = ((3 * p - 1.5 * p * p) * pull) / 22.25
      q.setX(i, x + (-y - 73.525) * Math.sin(a))
      q.setY(
        i,
        -73.525 + (y + 73.525) * Math.cos(a) - (p * p * (3 - p) * pull) / 2 - Math.max(0, -30.8 - x) * a,
      )
    }
    q.needsUpdate = true
  }
  let test,
    animation,
    progress = 0,
    plotY,
    queued = false
  function draw() {
    if (queued) return
    queued = true
    requestAnimationFrame(() => {
      renderer.render(scene, camera)
      queued = false
    })
  }
  function resize() {
    if (!test) return
    const w = stage.clientWidth,
      h = stage.clientHeight,
      scale = Math.max(test.camera[2] / h, test.camera[3] / w)
    Object.assign(camera, {
      left: (-w * scale) / 2,
      right: (w * scale) / 2,
      top: (h * scale) / 2,
      bottom: (-h * scale) / 2,
    })
    camera.updateProjectionMatrix()
    renderer.setSize(w, h)
    draw()
  }
  function reset() {
    const [target, eye] = test.camera
    controls.target.set(...target)
    camera.position.set(...eye).add(controls.target)
    camera.zoom = 1
    controls.update()
    resize()
  }
  function option(label, key, items) {
    const l = document.createElement('label')
    l.textContent = label
    const s = document.createElement('select')
    s.id = key
    items.forEach((name, i) => s.add(new Option(name, i, false, i === state[key])))
    s.onchange = () => {
      state[key] = Number(s.value)
      setup()
    }
    l.append(s)
    $('#options').append(l)
  }
  const load = () => option('Payload', 'count', ['Empty', 'One pump', 'Two pumps'])
  const closed = [[0, 0, 72], [220, -490, 310], 244, 250]
  function scenario(d) {
    const p = state.count
    if (mode === 'release') {
      option('Starting position', 'start', ['Let go at 108°', 'Lid already on the table'])
      load()
      option('Hinge drag', 'drag', ['8 mN·m', '40 mN·m'])
      const a = (state.start ? d.supported : d.release)[state.drag][p]
      const last = a.trace.at(-1)
      const lifted = a.frontPeak >= 0.1
      return {
        type: 'Side view · true scale',
        title: lifted ? 'The front lifts, then comes down' : 'Both halves rest on the table',
        description: state.start
          ? 'Start with the lid touching the table and the base level. The lid can take some of the weight while the cradle stays supported.'
          : lifted
            ? 'Let go while the lid is still in the air. The case rocks back briefly. Both halves come to rest on the table.'
            : 'With the pump load in the cradle, the front stays down as the lid swings onto the table.',
        status: 'Slow motion · 10×',
        numbers: [
          ['Lid first touches table', state.start ? 'At start' : unit(a.firstContact * 1000, 0) + ' ms'],
          ['Peak front lift', unit(a.frontPeak, 1) + ' mm'],
          ['Final gap under rear of base', unit(Math.max(0, last[10]), 1) + ' mm'],
        ],
        note: 'In side view, green dots mark table contact. Orange marks the raised front edge. The amount of lift depends on assumed hinge drag and table contact.',
        camera: [[0, 92, 107], [550, 0, 0], 274, 380],
        trace: a.trace,
        metric: (r) => Math.max(0, r[9]),
        name: 'Front lift',
        suffix: ' mm',
        digits: 1,
        apply: (r) => {
          slide.position.x = 27.2
          hinge(r[1])
          base.position.set(0, r[3], r[4])
          base.rotation.x = -r[2] * rad
          base.updateMatrixWorld(true)
          spots.forEach(({ dot, part, y, z }, i) => {
            const contact = r[9 + i] < 0.08
            dot.visible = contact || i === 0
            dot.material.color.setHex(contact ? 0x08766a : 0xb64c20)
            dot.position.set(0, y, z).applyMatrix4(part.matrixWorld)
            dot.position.x = 94
            if (contact) dot.position.z = 1
          })
        },
      }
    }
    if (mode === 'balance') {
      load()
      const a = d.balance[p]
      return {
        type: 'Slow angle sweep',
        title: p ? 'Weight stays inside the base' : 'Balance changes at ' + unit(a.onset, 1) + '°',
        description:
          'At each angle, hold the hinge position without supporting the lid’s weight. The arrow tracks the fore-aft center of mass. The dot marks the rear support line.',
        status: 'Base held level',
        numbers: [
          ['Balance margin at 108°', unit(a.margin[108], 1) + ' mm'],
          ['Minimum centered load at 108°', Math.ceil(a.minLoad) + ' g'],
          ['Mass with payload', unit(d.carry[p].mass, 0) + ' g'],
        ],
        note: 'Negative margin means the weight has moved behind the support edge. The sweep keeps the base level so the threshold is visible.',
        camera: [[0, 45, 90], [620, -65, 185], 275, 319],
        trace: a.margin.map((m, i) => [i, m]),
        name: 'Rear margin',
        metric: (r) => r[1],
        suffix: ' mm',
        digits: 1,
        apply: (r) => {
          slide.position.x = 27.2
          hinge(r[0])
          mark.visible = tip.visible = true
          tip.position.set(83, 41.6, 1)
          mark.position.set(83, 41.6 - r[1], 58)
          mark.setDirection(v(0, 0, -1))
          mark.setLength(56, 9, 5)
          mark.setColor(r[1] < 0 ? 0xb64c2b : 0x17766b)
        },
      }
    }
    if (mode === 'corner') {
      option('Lift point', 'side', ['Front left', 'Front right'])
      option('Hook clearance', 'slack', ['0.45 mm', '1.05 mm'])
      const a = d.corner[state.slack][state.side]
      return {
        type: 'Locked case',
        title: unit(a.lift) + ' mm of lift',
        description:
          'A 5 N upward force acts on one front corner. Toggle sides to see the effect of the latch sitting left of center.',
        status: 'Lid displacement shown at 10×',
        numbers: [
          ['Left corner', unit(a.trace.at(-1)[4]) + ' mm'],
          ['Right corner', unit(a.trace.at(-1)[5]) + ' mm'],
          ['Difference', unit(Math.abs(a.trace.at(-1)[4] - a.trace.at(-1)[5])) + ' mm'],
        ],
        note: 'Rigid shells with compliant stops. The larger gap adds 0.6 mm of assumed latch movement. The magnified view can show artificial separation.',
        camera: [[0, 0, 70], [80, -500, 110], 212, 222],
        trace: a.trace,
        metric: (r) => r[4 + state.side],
        name: 'Corner rise',
        suffix: ' mm',
        digits: 2,
        apply: (r) => {
          pivot(cap, a.center, r[2] * 10, r[3] * 10, 0, 0, 0, r[1] * 10)
          mark.visible = true
          mark.setDirection(v(0, 0, 1))
          mark.position.set(a.side * 56, -55, 73 + r[4 + state.side] * 10)
          mark.setLength(6 + 8 * r[6], 8, 5)
          mark.setColor(0xb45c2d)
        },
      }
    }
    if (mode === 'twist') {
      option('Side clearance', 'loss', ['0.20 mm', '0.10 mm'])
      const a = d.twist[state.loss]
      return {
        type: 'Locked case',
        title: unit(a.yaw, 2) + '° of twist',
        description:
          'A turning moment of 0.10 N·m acts on the lid. The four curved sockets take up clearance before resisting that twist.',
        status: 'Lid displacement shown at 15×',
        numbers: [
          ['Twist with hinges alone', unit(d.hingesOnly.yaw, 2) + '°'],
          ['Reduction from rim', unit(100 * (1 - a.yaw / d.hingesOnly.yaw), 0) + '%'],
          ['Modeled hinge side play', '±0.5 mm'],
        ],
        note: 'Both runs use two bearings and omit lateral support from the latch. The comparison disables rim contact. A smaller gap could make closing harder.',
        camera: [[0, 0, 68], [130, -260, 570], 225, 226],
        trace: a.trace,
        metric: (r) => r[3],
        name: 'Twist',
        suffix: '°',
        digits: 3,
        apply: (r) => pivot(cap, a.center, 0, 0, 15 * r[3] * rad, 15 * r[1], 15 * r[2]),
      }
    }
    if (mode === 'seat') {
      option('Initial side offset', 'alignment', ['Left 0.45 mm', 'Centered', 'Right 0.45 mm'])
      const a = d.seat[state.alignment]
      return {
        type: 'Guided closure',
        title: state.alignment === 1 ? 'Centered approach' : 'The rim guides the lid',
        description:
          'The lid moves through the final 14° of closing. Side movement and twist respond to contact as the tongues enter the sockets.',
        status: 'Side motion shown at 10×',
        numbers: [
          ['Final center offset', unit(Math.abs(a.finalX), 3) + ' mm'],
          ['Final twist', unit(Math.abs(a.yaw), 3) + '°'],
        ],
        note: 'The closing angle is driven. The contact model allows small compression and omits sticking. A final seated pose does not guarantee a bind-free print.',
        camera: [[0, 0, 80], [135, -435, 190], 229, 225],
        trace: a.trace,
        metric: (r) => r[1],
        name: 'Side offset',
        suffix: ' mm',
        digits: 3,
        apply: (r) => {
          hinge(r[4])
          slide.position.x = 27.2
          cap.position.x += 10 * r[1]
          cap.position.y += 10 * r[2]
          cap.rotateOnWorldAxis(v(0, 0, 1), r[3] * rad)
        },
      }
    }
    if (mode === 'latch') {
      option('Shake at 6 Hz', 'shake', ['1 g', '3 g', '5 g'])
      option('Outward play', 'outward', ['0 mm', '0.2 mm', '0.4 mm'])
      option('Spring and friction', 'soft', ['PLA · standard friction', 'Softer · low friction at 5 g'])
      const soft = state.soft === 1
      if (soft)
        for (const id of ['#outward', '#shake']) {
          $(id).value = '2'
          $(id).disabled = true
        }
      const a = soft ? d.softLatch : d.latch[state.outward][state.shake]
      return {
        type: soft ? 'Sideways shake · to crest' : 'Six sideways cycles',
        title: a.crossed ? 'Reached the crest' : 'Detent holds in this run',
        description:
          'The case is the reference frame. The sliding latch moves against the bent spring under alternating acceleration.',
        status: 'Latch travel · true scale',
        numbers: [
          ['Peak slide travel', unit(a.peak) + ' mm'],
          ['Start of detent crest', unit(a.crest) + ' mm'],
          ['Cam peak resistance', unit(a.peakForce) + ' N'],
        ],
        note: soft
          ? 'At 5 g, 0.4 mm outward play, 1.6 GPa stiffness and 0.05 friction, the latch reached the crest. The test ends there. Full unlocking remains untested.'
          : 'This assumes a 2.58 GPa spring and 0.15 sliding friction. Select the softer spring to see a more demanding 5 g run.',
        camera: [[-16, -68, 63], [60, -400, -85], 62, 85],
        trace: a.trace,
        metric: (r) => r[1],
        name: 'Slide movement',
        suffix: ' mm',
        digits: 2,
        apply: (r) => {
          slide.position.x = r[1]
          slide.position.y = -0.2 * (soft ? 2 : state.outward)
          flex(r[2])
        },
      }
    }
    option('Payload', 'load', ['Empty', 'One pump', 'Two pumps'])
    const a = d.carry[state.load]
    return {
      type: 'Static beam analysis',
      title: unit(a.deflection, 3) + ' mm of flex',
      description:
        'The raised handle supports the case at the center of the grip. Move the slider to scale the applied load from zero to full weight.',
      status: 'Handle flex shown at 50×',
      numbers: [
        ['Suspended mass', unit(a.mass, 0) + ' g'],
        ['Full static load', unit(a.load) + ' N'],
        ['Center flex', unit(a.deflection, 3) + ' mm'],
      ],
      note: 'Linear beam estimate with fixed ends and an equivalent hollow section. It does not test the screw bosses, layer adhesion or breaking strength.',
      camera: [[0, 0, 122], [120, -510, 223], 206, 219],
      trace: Array.from({ length: 101 }, (_, i) => [i, (i * a.deflection) / 100]),
      name: 'Grip flex',
      metric: (r) => r[1],
      digits: 3,
      suffix: ' mm',
      apply: (r) => {
        pivot(bail, [0, 8, 136], -Math.PI / 2, 0, 0)
        bendGrip(a.nodes, r[0] / 100)
      },
    }
  }
  function position(value) {
    progress = Math.max(0, Math.min(1, value))
    const rows = test.trace,
      target = progress * rows.at(-1)[0]
    let lo = 0,
      hi = rows.length - 1
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1
      if (rows[mid][0] < target) lo = mid
      else hi = mid
    }
    const a = rows[lo],
      b = rows[hi],
      u = (target - a[0]) / (b[0] - a[0] || 1),
      r = a.map((x, i) => x + u * (b[i] - x))
    test.apply(r)
    $('#time').value = Math.round(progress * 1000)
    $('output').textContent =
      mode === 'balance'
        ? unit(target, 1) + '°'
        : mode === 'carry'
          ? unit(target, 0) + '%'
          : unit(target * 1000, 0) + ' ms'
    $('#live').textContent = unit(test.metric(r), test.digits) + test.suffix
    $('#dot').setAttribute('cx', 300 * progress)
    $('#dot').setAttribute('cy', plotY(test.metric(r)))
    $('#marker').setAttribute('d', 'M' + 300 * progress + ' 2v81')
    draw()
  }
  function pause() {
    cancelAnimationFrame(animation)
    animation = 0
    $('#play').textContent = progress >= 1 ? 'Replay' : 'Play'
  }
  function setup() {
    pause()
    $('#options').replaceChildren()
    const d = results[$('#profile').value]
    test = scenario(d)
    for (const [id, text] of Object.entries({
      '#type': test.type,
      h2: test.title,
      '#intro': test.description,
      '#note': test.note,
      '#status': test.status,
      '#measure': test.name,
    }))
      $(id).textContent = text
    $('#numbers').innerHTML = test.numbers
      .map(([k, val]) => '<div class="row"><span>' + k + '</span><strong>' + val + '</strong></div>')
      .join('')
    for (const b of document.querySelectorAll('nav button'))
      b.setAttribute('aria-pressed', b.dataset.id === mode)
    for (const obj of [base, cap, bail, slide]) {
      obj.rotation.set(0, 0, 0)
      obj.position.set(0, 0, 0)
    }
    bench.visible = mode === 'release'
    table.visible = !bench.visible
    lidShell.material.color.setHex(bench.visible ? 0x73beb2 : colors.shell)
    for (const { dot } of spots) dot.visible = false
    tip.visible = mark.visible = false
    grip.attributes.position.array.set(original)
    grip.attributes.position.needsUpdate = true
    flex(0)
    pumps.forEach(
      (obj, i) =>
        (obj.visible =
          i < (mode === 'carry' ? state.load : ['release', 'balance'].includes(mode) ? state.count : 0)),
    )
    const trace = test.trace,
      values = trace.map(test.metric)
    const low = Math.min(...values, 0),
      high = Math.max(...values, mode === 'release' ? 1 : 0)
    plotY = (y) => 76 - (66 * (y - low)) / (high - low || 1)
    $('#curve').setAttribute(
      'd',
      trace
        .map(
          (r, i) =>
            (i ? 'L' : 'M') + ((300 * r[0]) / trace.at(-1)[0]).toFixed(2) + ' ' + plotY(values[i]).toFixed(2),
        )
        .join(''),
    )
    $('#zero').setAttribute('d', low < 0 ? 'M0 ' + plotY(0) + 'h300' : '')
    reset()
    position(mode === 'balance' ? 108 / 118 : mode === 'carry' ? 1 : 0)
    pause()
  }
  for (const [key, title] of Object.entries(tabs)) {
    const b = document.createElement('button')
    b.textContent = title
    b.dataset.id = key
    b.onclick = () => {
      mode = key
      history.replaceState(null, '', '#' + mode)
      setup()
    }
    $('nav').append(b)
  }
  $('#time').oninput = (e) => {
    position(Number(e.target.value) / 1000)
    pause()
  }
  $('#profile').onchange = setup
  $('#reset').onclick = reset
  $('#play').onclick = () => {
    if (animation) {
      pause()
      return
    }
    if (progress >= 1) position(0)
    const at = performance.now(),
      from = progress,
      duration = mode === 'release' ? 5600 : mode === 'latch' ? 6000 : mode === 'balance' ? 5200 : 3200
    $('#play').textContent = 'Pause'
    function step(now) {
      position(from + (now - at) / duration)
      if (progress < 1) animation = requestAnimationFrame(step)
      else pause()
    }
    animation = requestAnimationFrame(step)
  }
  controls.addEventListener('change', () => {
    // Contact dots lie in the projection plane. Hide them when orbiting.
    const side = camera.position.clone().sub(controls.target).normalize().x > 0.9999
    for (const { dot } of spots) dot.scale.setScalar(side ? 1 : 0)
    draw()
  })
  new ResizeObserver(resize).observe(stage)
  setup()
}
start().catch((e) => {
  $('#status').textContent = 'Could not start the 3D viewer. Check WebGL support.'
  console.error(e)
})
