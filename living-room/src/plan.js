import { W, D, H, door, windowBay, kitchen, hall, sideRoom, fire } from './model.js'

import { K, L, rooms, sinkRun as S, cookRun as C, rangeDepth, pantryStart } from './layout.js'

// Annotate the same orthographic projection used for the rendered geometry.
export function annotate(svg, camera, focus, cart) {
  const width = innerWidth,
    height = innerHeight,
    s = width / (camera.right - camera.left)
  const small = width < 740 || height < 510,
    margin = small ? 28 : 46
  const X = (u) => width / 2 + (u - camera.position.x) * s
  const Y = (v) => height / 2 + (v - camera.position.z) * s
  let markup = ''
  function line(x, y, u, v, style = 'tick') {
    markup += `<path class="${style}" d="M${x} ${y}L${u} ${v}"/>`
  }
  function text(x, y, t, style, rotate = 0) {
    markup += `<text class="${style}" text-anchor="middle" dominant-baseline="middle"
      transform="translate(${x} ${y}) rotate(${rotate})">${t}</text>`
  }
  function label(x, z, t, rotation = 0) {
    const w = t.length * (small ? 5.7 : 6.6) + 16
    markup += `<rect class="callout" width="${w}" height="23" x="${-w / 2}" y="-11.5" rx="6"
      transform="translate(${X(x)} ${Y(z)}) rotate(${rotation})"/>`
    text(X(x), Y(z) + 0.5, t, 'note', rotation)
  }
  const { x: origin, w, d } = rooms[focus]
  const left = X(origin) - margin,
    top = Y(0) - margin
  const fmt = (n) => '≈ ' + n.toFixed(2) + ' m'
  const dx = small ? 37 : 43
  for (const dir of [-1, 1]) {
    const u = X(origin + (dir === 1 ? w : 0)),
      v = Y(dir === 1 ? d : 0)
    line(X(origin + w / 2) + dir * dx, top, u, top)
    line(u, top - 5, u, top + 5)
    line(left, Y(d / 2) + dir * dx, left, v)
    line(left - 5, v, left + 5, v)
  }
  text(X(origin + w / 2), top, fmt(w), 'size')
  text(left, Y(d / 2), fmt(d), 'size', -90)
  function pane(x, z, run, vert = false) {
    const edge = (u, v) => (vert ? [X(x - v), Y(z + u)] : [X(x + u), Y(z + v)])
    line(...edge(0, -0.055), ...edge(run, -0.055), 'edge')
    for (const f of [0, 0.5, 1]) line(...edge(f * run, 0), ...edge(f * run, -0.12), 'edge')
  }
  if (focus === 'all' || focus === 'dining') {
    const x = door.x,
      r = door.width * s
    line(X(x), Y(0), X(x), Y(door.width), 'edge')
    markup += `<path class="arc" fill="none" d="M${X(x)} ${Y(door.width)}a${r} ${r} 0 0 0 ${r} ${-r}"/>`
    pane(windowBay.x, 0, windowBay.width)
    if (focus === 'dining') {
      label(windowBay.x + windowBay.width / 2, 0.26, 'Window')
      label(x + 0.53, small ? 1.46 : 1.21, 'Exterior door')
      label(fire.x, fire.z, 'Fireplace')
      label(W - 0.25, kitchen.z + 0.5 * kitchen.width, 'Kitchen', -90)
      label(0.27, D - hall * 0.5, 'Hall')
      label(sideRoom.x + 0.5 * sideRoom.width, D - 0.25, width < 360 ? 'Carpet' : 'Carpeted room')
      label(W - 0.43, D - 0.62, 'Built-in', -90)
    }
  }
  if (focus === 'all' || focus === 'kitchen') {
    pane(K.x + K.window.center - K.window.width / 2, 0, K.window.width)
    if (focus === 'kitchen') {
      label(K.x + S.fridge.center, 0.363, 'Fridge')
      label(K.x + S.sink.center, 0.34, 'Sink')
      label(K.x + S.dishwasher.center, 0.34, s < 118 ? 'DW' : 'Dishwasher')
      label(K.x + C.range.center, K.d - 0.39, 'Range')
      label(K.x + C.tower.center, K.d - 0.307, s < 118 ? 'MW' : 'Microwave')
      if (cart) label(K.x + K.cart.x + K.cart.w / 2, K.cart.z + K.cart.d / 2, 'Island')
      label(K.x + 0.2, kitchen.z + kitchen.width / 2, 'Dining', -90)
      label(K.x + K.w - 0.18, K.opening.start + K.opening.width / 2, 'Laundry', -90)
      label(K.x + K.door.start + K.door.width / 2, K.d - 0.145, 'Door')
      if (s > 118) {
        const x = X(K.x + K.cart.x + K.cart.w * 0.73)
        const distance = (a, b) => {
          line(x, Y(a), x, Y(b))
          for (const z of [a, b]) line(x - 4, Y(z), x + 4, Y(z))
          text(x + 8, (Y(a) + Y(b)) / 2, '≈ ' + Math.round((b - a) * 100) + ' cm', 'note', -90)
        }
        if (cart) {
          distance(K.depth, K.cart.z)
          distance(K.cart.z + K.cart.d, K.d - rangeDepth)
        } else distance(K.depth, K.d - rangeDepth)
      }
    }
  }
  if (focus === 'all' || focus === 'laundry') {
    pane(L.x + L.w, L.window.center - L.window.width / 2, L.window.width, true)
    if (focus === 'laundry') {
      label(L.x + L.tower.w / 2, 0.311, 'Utility', s < 116 ? -90 : 0)
      for (const [unit, name] of [
        [L.dryer, 'Dryer'],
        [L.washer, 'Washer'],
      ])
        label(L.x + unit.x + unit.w / 2, 0.52, name)
      label(L.x + L.w - 0.123, 0.932, 'Window', -90)
      label(L.x + L.w - L.pantry.d / 2, pantryStart + L.pantry.w / 2, 'Pantry', -90)
      label(L.x + 0.143, K.opening.start + K.opening.width / 2, 'Kitchen', -90)
      label(L.x + L.door.start + L.door.width / 2, L.d - 0.174, 'Door')
      const y = Y(L.step) + 23
      const a = X(L.x + L.passage),
        b = X(L.x + L.w)
      line(a, y, b, y)
      for (const x of [a, b]) line(x, y - 5, x, y + 5)
      text((a + b) / 2, y + 16, fmt(L.w - L.passage), 'size')
      const x = a + 25
      const low = Y(d)
      line(x, y + 28, x, low)
      line(x - 5, low, x + 5, low)
      text(x + 16, (y + low) / 2 + 15, fmt(d - L.step), 'size', -90)
    }
  }
  if (focus === 'all') {
    label(W / 2, D / 2, 'Dining')
    label(K.x + K.w / 2, K.d / 2, 'Kitchen', s < 26 ? -90 : 0)
    label(L.x + L.w / 2, 1.42, 'Laundry', s < 39 ? -90 : 0)
  }
  svg.innerHTML = markup
}

// Draw dimension strings on front projections of the same 3D assemblies.
// The horizontal string shows bay widths. Vertical ticks are levels above
// finished floor, particularly useful for the pantry and the lifted lid.
export function elevation(svg, camera, room, index, top, bottom) {
  const kitchen = room === 'kitchen',
    second = index === 1
  const wall = kitchen ? K : L
  const width = second && !kitchen ? L.step : wall.w
  const small = innerWidth < 740 || innerHeight < 510
  const margin = small ? 55 : 90
  const scale = Math.min((innerWidth - 2 * margin) / width, (innerHeight - top - bottom - 78) / H)
  const half = (H * scale) / 2
  const y0 = innerHeight / 2 + (top - bottom) / 2 + half - 18
  const x0 = innerWidth / 2 - (width * scale) / 2 - (small ? 13 : 19)
  const shift = (innerWidth / 2 - x0) / scale
  const height = (y0 - innerHeight / 2) / scale
  // Frontal camera normals for sink / machines, range, then pantry.
  if (!second) camera.position.set(wall.x + shift, height, 6)
  else if (kitchen) camera.position.set(K.x + K.w - shift, height, K.d - 6)
  else camera.position.set(L.x + L.w - 6, height, shift)
  camera.up.set(0, 1, 0)
  camera.lookAt(
    second && !kitchen ? L.x + L.w : camera.position.x,
    height,
    second ? (kitchen ? K.d : shift) : 0,
  )
  camera.right = innerWidth / (2 * scale)
  camera.top = innerHeight / (2 * scale)
  camera.left = -camera.right
  camera.bottom = -camera.top
  camera.updateProjectionMatrix()
  let marks = ''
  const x = (u) => x0 + u * scale,
    y = (u) => y0 - u * scale
  const line = (a, b, c, d) => (marks += '<path class="tick" d="M' + a + ' ' + b + 'L' + c + ' ' + d + '"/>')
  const note = (a, b, str, anchor = 'middle') =>
    (marks +=
      '<text class="size" text-anchor="' + anchor + '" x="' + a + '" y="' + b + '">' + str + '</text>')
  const cm = (v) => Math.round(v * 100)
  let spans, levels
  if (kitchen) {
    spans = Object.values(second ? C : S)
      .filter((u) => u.width)
      .map((u) => u.width)
    if (second) spans.reverse()
    levels = [K.counter, K.upper, K.soffit, H]
  } else if (!second) {
    spans = [
      L.tower.w,
      L.dryer.x - L.tower.w,
      L.dryer.w,
      L.washer.x - L.dryer.x - L.dryer.w,
      L.washer.w,
      L.w - L.washer.x - L.washer.w,
    ]
    levels = [L.ledge.h, L.upper.bottom, H]
  } else {
    spans = [
      L.window.center - L.window.width / 2,
      L.window.width,
      pantryStart - L.window.center - L.window.width / 2,
      L.pantry.w,
    ]
    levels = [L.pantry.h, ...L.pantry.heights, H]
  }
  const base = y0 + 15,
    right = x(width) + 16
  line(x0, base, x(width), base)
  let u = 0
  for (const length of spans) {
    if (length * scale > 22) note(x(u + length / 2), base + 18, cm(length))
    if (length * scale > 4) line(x(u), base - 5, x(u), base + 5)
    u += length
  }
  line(x(width), base - 5, x(width), base + 5)
  line(right, y0, right, y(H))
  for (const h of [0, ...levels]) {
    line(right - 5, y(h), right + 5, y(h))
    note(right + 9, y(h) + 4, cm(h), 'start')
  }
  note(innerWidth / 2, y(H) - 18, 'Estimated widths and heights in cm')
  svg.innerHTML = marks
}
