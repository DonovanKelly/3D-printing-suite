import * as T from 'three'

// All surface patterns are generated here. No photos, web assets or random
// changes to the material between sessions.
export function randomSequence(seed) {
  return () => (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296
}

function surface(name, w, h, shade) {
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  const ctx = canvas.getContext('2d')
  const img = ctx.createImageData(w, h)
  let i = 0
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const rgb = shade(x, y)
      img.data[i++] = rgb[0]
      img.data[i++] = rgb[1]
      img.data[i++] = rgb[2]
      img.data[i++] = 255
    }
  ctx.putImageData(img, 0, 0)
  const map = new T.CanvasTexture(canvas)
  map.name = name
  map.anisotropy = 8
  map.colorSpace = T.SRGBColorSpace
  return map
}

const mix = (a, b, t) => a + (b - a) * t
const smooth = (t) => t * t * (3 - 2 * t)
const rng = randomSequence(7235)
const values = Float32Array.from({ length: 65536 }, () => rng() * 2 - 1)
function noise(x, y) {
  const ix = Math.floor(x),
    iy = Math.floor(y)
  const p = ix + iy * 283
  const u = smooth(x - ix),
    v = smooth(y - iy)
  return mix(
    mix(values[p & 65535], values[(p + 1) & 65535], u),
    mix(values[(p + 283) & 65535], values[(p + 284) & 65535], u),
    v,
  )
}

// Planks run parallel to the kitchen wall. Grain follows individual
// boards, with independent end joints and slightly wandering fibers.
function oak(door = false) {
  const count = door ? 1 : 30,
    w = door ? 512 : 1920,
    h = door ? 1024 : 1440
  const random = randomSequence(161)
  const boards = Array.from({ length: count }, () => ({
    shift: random() * 434,
    phase: random() * 300,
    tone: random() - 0.5,
  }))
  return surface(door ? 'Stained oak' : 'Honey oak', w, h, (x, y) => {
    const board = boards[Math.floor((x * count) / w)]
    const Y = y + board.shift
    const joint = Math.floor(Y / 434)
    const u = x + board.phase + (door ? 0 : 73 * joint)
    const v = Y + 0.41 * u
    const knot = noise(u / 59, v / 94)
    const s = u + noise(u / 64, Y / 162) * 6 + noise(u / 38, Y / 52) * 1.4
    const figure = noise(s / 13, Y / 140)
    const fibers = noise(s / 2.2, Y / 55) * 10 + noise(s / 1.15, Y / 16) * 5
    const ring = Math.sin(s * 1.9 + noise(s / 16, Y / 97) * 13 + figure * 4)
    const edge = door ? 0 : x % 64 === 0 || Math.floor(Y) % 434 === 0 ? -34 : x % 64 === 1 ? 7 : 0
    let tone =
      board.tone * 18 +
      noise(board.phase, joint) * 11 +
      figure * 16 +
      fibers +
      ring * 3 +
      knot * 6 +
      random() * 6 -
      3 +
      edge
    if (door) {
      tone = tone * 0.59
      return [157 + tone, 99 + tone * 0.82, 56 + tone * 0.66]
    }
    return [198 + tone, 151 + tone * 1.08, 94 + tone]
  })
}

export function maple() {
  const random = randomSequence(73)
  return surface('Maple staves', 512, 64, (x, y) => {
    const v = y + noise(x / 173, y / 49) * 6
    const t = noise(x / 122, v / 7) * 11 + noise(x / 48, v / 1.9) * 6 + random() * 6
    return [224 + t, 187 + t, 134 + t * 0.94]
  })
}

function cloud(name, k) {
  return surface(name, 256, 256, (x, y) => {
    const t =
      221 +
      k *
        (noise(x / 50, y / 50) * 14 +
          noise(x / 16, y / 16) * 5 +
          noise(x / 7, y / 7) * 5 +
          noise(x / 3, y / 3) * 6 +
          12 * rng())
    return [t, t, t]
  })
}
export function finishes() {
  function paint(name, color, props = {}) {
    return new T.MeshStandardMaterial({ name, color, roughness: 0.8, ...props })
  }
  const metal = (name, color, roughness) =>
    paint(name, color, { metalness: 0.55, roughness, toneMapped: false })
  const brick = cloud('Fired clay', 1.65)
  const wood = oak(true)
  const light = surface('Diffuse sky', 8, 256, (x, y) => [164 + y * 0.355, 204 + y * 0.174, 222 + y * 0.105])
  return {
    wall: paint('Warm plaster', 0xf0ede5),
    trim: paint('White satin trim', 0xfffdf8, { roughness: 0.48 }),
    reveal: paint('Frame recess', 0xcac5b7),
    panel: paint('Cabinet inset', 0xe0ded6),
    cap: paint('Section edge', 0xbdb6aa),
    plinth: paint('Floor edge', 0x967556),
    floor: paint('Oak boards', 0xeeeae0, { map: oak(), roughness: 0.68 }),
    tile: paint('Limestone tile', 0xf9ecd6, { map: cloud('Tumbled stone', 0.63), roughness: 0.46 }),
    grout: paint('Grout', 0xa2927b),
    mortar: paint('Hearth mortar', 0xb09a82),
    bricks: [0xc48160, 0xc09577, 0xbc7653, 0x985942, 0xb48670, 0xd39262, 0x935d50, 0xb16a47].map((c, i) =>
      paint('Brick ' + (i + 1), c, { map: brick }),
    ),
    oak: paint('Door timber', 0xffffff, { map: wood, roughness: 0.47 }),
    stain: paint('Recessed timber', 0xc6aea0, { map: wood }),
    edge: paint('Oiled oak edging', 0x794727),
    bronze: metal('Oil-rubbed hardware', 0x372f2a, 0.38),
    iron: metal('Black iron', 0x2a2929, 0.46),
    stove: metal('Black enamel', 0x313237, 0.26),
    flue: metal('Flue seams', 0x24242a, 0.31),
    firebox: paint('Firebox lining', 0x211e1b, { side: T.DoubleSide, toneMapped: false }),
    ash: paint('Firebrick', 0x5c5145, { map: brick }),
    sun: paint('Daylight glazing', 0x344550, {
      emissive: 0xffffff,
      emissiveMap: light,
      emissiveIntensity: 1.06,
      roughness: 0.35,
    }),
    slat: paint('Venetian blinds', 0xd5d8d5, {
      vertexColors: true,
      emissive: 0xd5e1e7,
      emissiveIntensity: 0.075,
    }),
    wicker: paint('Woven reed', 0xc89556, {
      side: T.DoubleSide,
      emissive: 0xf19740,
      emissiveIntensity: 0.16,
    }),
    warp: paint('Cane ribs', 0x966032),
    bulb: paint('Warm lamp', 0xfff8df, { emissive: 0xffe9b9, emissiveIntensity: 1.4 }),
    white: paint('Recessed light', 0xffffff, { emissive: 0xfff4de, emissiveIntensity: 1 }),
  }
}
