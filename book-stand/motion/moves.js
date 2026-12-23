// Coordinates follow the GLB assembly in millimetres. Y is up. All rotations
// are about X. Each printed section and its fasteners move as one body.
const turn = Math.PI / 2
const ease = (t) => (t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t))
export const shift = (x = 0, y = 0, z = 0) => [x, y, z, 1, 0]

function pivot(y, z, angle, x = 0) {
  const c = Math.cos(angle)
  const s = Math.sin(angle)
  return [x, y - c * y + s * z, z - s * y - c * z, c, s]
}

export const hinges = {
  arm: { x: 78.35, y: 413.8, z: -260, pitch: -25.4, size: 5 },
  Left: { x: -311.65, y: 18, z: -249, pitch: 23, size: 4 },
  Right: { x: 308.35, y: 18, z: -249, pitch: 23, size: 4 },
}

export const plans = {
  Shelf: ['arm', 'post', 'Left', 'Right'],
  Pack: ['arm', 'post', 'stem', 'Left', 'Right', 'Left wing', 'Right wing'],
  Fold: ['arm', 'Left', 'Right'],
}

export const summary = {
  Shelf: '5 sections   /   No tools',
  Pack: '8 sections   /   No tools',
  Fold: '1 frame   /   Hex keys',
}

const lead = 1.6
const pause = 1.25
function timing(name) {
  const period = name === 'Fold' ? 5.6 : 2.45
  const travel = period * plans[name].length
  return { period, travel, duration: Math.round(200 * (lead + travel + pause)) / 100 }
}
export const duration = (name) => timing(name).duration

function release(part, t, pack) {
  // Clear the entire overlap before separating the sections sideways.
  const up = ease((t - 0.08) / 0.46)
  const across = ease((t - 0.55) / 0.39)
  if (part === 'arm') return shift(286 * across, 96 * up)
  if (part === 'post') return shift(-157 * across, (pack ? 94 : 119) * up)
  if (part === 'stem') return shift(20 * across, 124 * up)
  const sign = part.startsWith('Left') ? -1 : 1
  const wing = part.endsWith('wing')
  const down = ease((t - 0.78) / 0.19)
  const slide = ease((t - 0.48) / 0.29)
  return shift(
    wing ? sign * 92 * slide : 0,
    70 * (ease((t - 0.08) / 0.39) - down),
    wing ? 0 : 145 * slide,
  )
}

// The two screws stay in their holes. A quarter turn illustrates the action.
// The real amount of loosening depends on the joint.
function fasteners(part, t) {
  const h = hinges[part]
  const tool = []
  const screws = []
  for (let index = 0; index < 2; index++) {
    const u = (Math.min(t, 1 - t) - 0.022 - index * 0.15) / 0.145
    const amount = ease((u - 0.2) / 0.6)
    const y = h.y + index * h.pitch
    const slack = amount * (h.size === 5 ? 0.2 : 0.175)
    screws.push(pivot(y, h.z, amount * turn, slack))
    if (u > 0 && u < 1) {
      const enter = ease(Math.min(u, 1 - u) / 0.2)
      const a = amount * turn
      tool.push([h.x + slack - 1.3 + (1 - enter) * 22, y, h.z, Math.cos(a), Math.sin(a)])
    }
  }
  return { screws, tool: tool[0] }
}

function instruction(name, part, back, progress) {
  if (name === 'Fold') {
    const arm = part === 'arm'
    const item = arm ? 'arm' : part.toLowerCase() + ' foot'
    const pair = arm ? 'M5' : 'M4'
    if (progress < 0.33)
      return ['Loosen both screws', 'Support the ' + item + '. Keep both ' + pair + ' screws in place.']
    if (progress > 0.67)
      return ['Tighten both screws', 'Hold the ' + item + ' still as you tighten the ' + pair + ' pair.']
    return [(back ? 'Lower the ' : 'Raise the ') + item, 'Turn the hinge to the end of the curved slot.']
  }
  if (part === 'arm')
    return back
      ? ['Fit the arm', 'Line up the groove above the shoe. Slide it down to the stop.']
      : ['Lift off the arm', 'Hold the post down. Lift the arm 90 mm, then move it right.']
  if (part === 'post' || part === 'stem') {
    const label = name === 'Shelf' ? 'post' : part === 'post' ? 'upper post' : 'lower post'
    return [
      (back ? 'Seat the ' : 'Lift the ') + label,
      back
        ? 'Lower it straight into the socket until it seats.'
        : part === 'stem'
          ? 'Hold the hub down as you lift the socket section.'
          : 'Pull straight up. Leave the height shoe in place.',
    ]
  }
  const piece = part.toLowerCase() + (part.endsWith('wing') ? '' : ' foot')
  return [
    (back ? 'Fit the ' : 'Lift the ') + piece,
    back
      ? 'Align the flared end above its slot. Lower it to the table.'
      : 'Lift straight up until the flared end clears the slot.',
  ]
}

export function frame(name, time) {
  const { period, travel, duration } = timing(name)
  const back = time >= duration / 2
  const elapsed = (back ? duration - time : time) - lead
  const plan = plans[name]
  const fold = name === 'Fold'
  const poses = { rail: shift(), post: shift() }
  let action = null
  plan.forEach((part, i) => {
    const t = Math.max(0, Math.min(1, elapsed / period - i))
    if (fold) {
      const { y, z } = hinges[part]
      poses[part] = pivot(y, z, -turn * ease((t - 0.33) / 0.34))
    } else poses[part] = release(part, t, name === 'Pack')
    if (elapsed >= i * period && elapsed < (i + 1) * period) {
      const progress = back ? 1 - t : t
      const [title, detail] = instruction(name, part, back, progress)
      action = {
        part,
        title,
        detail,
        progress,
        step: back ? plan.length - i : i + 1,
        ...(fold ? fasteners(part, t) : {}),
      }
    }
  })
  if (!action) {
    if (elapsed >= travel) {
      action = fold
        ? {
            title: 'One folded frame',
            detail: 'Support it upright or lay it flat. The hinges have no latch.',
          }
        : {
            title: name === 'Shelf' ? 'Five sections' : 'Eight sections',
            detail: 'All screws stay in place. The arm and tray stay together.',
          }
    } else {
      action = back
        ? {
            title: 'Ready to check',
            detail: 'Check that all joints are secure before loading the phone.',
          }
        : {
            title: 'Start at 17 inches',
            detail: 'Remove the phone and book. Support the stand as you work.',
          }
    }
  }
  return { name, time, back, duration, poses, ...action, apart: elapsed >= travel }
}
