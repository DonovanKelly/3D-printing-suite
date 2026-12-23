import { frame, plans, duration, summary } from './moves.js'
import { createView, loadStand, jointTitle } from './render.js'
import poses from '../poses.json'
import Shelf from '../Shelf.glb'
import Pack from '../Pack.glb'
import Fold from '../Fold.glb'

const root = document.getElementById('compare-scanner-joints')
const find = (query) => root.querySelector(query)
const toggle = find('[data-toggle]')
const slider = find('input')
const [scene, detail] = root.querySelectorAll('canvas')
const buttons = root.querySelectorAll('[data-design]')
const clock = (s) => Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0')
const reduced = matchMedia('(prefers-reduced-motion: reduce)')
const models = {}
let paint, zoom
let name = 'Shelf',
  time = 0,
  playing = false,
  last = 0,
  request
let shown

function theme() {
  const swatch = document.createElement('span')
  swatch.hidden = true
  root.append(swatch)
  const chip = document.createElement('canvas').getContext('2d', { willReadFrequently: true })
  function rgb(key) {
    swatch.style.color = 'var(--' + key + ')'
    chip.fillStyle = getComputedStyle(swatch).color
    chip.fillRect(0, 0, 1, 1)
    return [...chip.getImageData(0, 0, 1, 1).data.slice(0, 3)]
  }
  const mix = (a, b, amount) =>
    '#' +
    rgb(a)
      .map((c, i) =>
        Math.round(c * (1 - amount) + rgb(b)[i] * amount)
          .toString(16)
          .padStart(2, '0'),
      )
      .join('')
  const palette = {
    rail: mix('muted-foreground', 'background', 0.28),
    steel: mix('foreground', 'background', 0.78),
    light: mix('viz-series-1', 'background', 0.08),
    joint: mix('viz-series-1', 'foreground', 0.34),
    grip: mix('viz-series-1', 'foreground', 0.45),
    splice: mix('viz-series-1', 'muted-foreground', 0.22),
    active: mix('viz-series-2', 'foreground', 0),
    key: mix('viz-series-3', 'foreground', 0.1),
    grid: mix('foreground', 'background', 0) + '10',
    shadow: mix('foreground', 'background', 0),
  }
  swatch.remove()
  paint = createView(scene, palette)
  zoom = createView(detail, palette)
  show()
}

function show() {
  const model = models[name]
  if (!model || !paint) return
  const s = frame(name, time)
  paint(model, s)
  zoom(model, s, true)
  slider.value = time
  const text = clock(time) + ' / ' + clock(s.duration)
  find('[data-time]').textContent = text
  slider.setAttribute('aria-valuetext', text)
  if (shown === name + s.title + s.detail + s.step + s.back) return
  shown = name + s.title + s.detail + s.step + s.back
  const fold = name === 'Fold'
  const phase = s.back ? (fold ? 'Unfold' : 'Reassemble') : fold ? 'Fold' : 'Take apart'
  find('[data-step]').textContent = s.step
    ? phase + ' · ' + s.step + ' of ' + plans[name].length
    : s.apart
      ? 'Storage'
      : s.back
        ? 'Assembled'
        : 'Before you start'
  find('[data-title]').textContent = s.title
  find('[data-detail]').textContent = s.detail
  find('[data-active]').hidden = !s.part
  find('[data-joint]').textContent = jointTitle(s)
  detail.setAttribute('aria-label', jointTitle(s))
  find('[data-summary]').textContent = summary[name]
}

function tick(stamp) {
  if (!playing) return
  if (last) time = Math.min(duration(name), time + Math.min(0.12, (stamp - last) / 1000))
  last = stamp
  show()
  if (time >= duration(name)) play(false)
  else request = requestAnimationFrame(tick)
}

function play(on) {
  cancelAnimationFrame(request)
  playing = on
  last = 0
  toggle.textContent = on ? 'Pause' : time >= duration(name) ? 'Replay' : 'Play'
  if (on) request = requestAnimationFrame(tick)
}
function choose(variant, position, run) {
  name = variant
  time = Math.max(0, Math.min(duration(name), position))
  slider.max = duration(name)
  for (const button of buttons)
    button.setAttribute('aria-pressed', String(button.dataset.design === name))
  play(run)
  show()
}
function save() {
  window.openai
    ?.setWidgetState?.({ modelContent: { design: name }, privateContent: { time } })
    ?.catch(() => {})
}
function restore(state) {
  if (!state || !Object.hasOwn(plans, state.modelContent?.design)) return false
  const t = state.privateContent?.time
  // The host echoes a save immediately. Keep a running replay at that position.
  if (state.modelContent.design === name && t === time) return true
  choose(state.modelContent.design, Number.isFinite(t) ? t : 0, false)
  return true
}
async function start() {
  await Promise.all(
    Object.entries({ Shelf, Pack, Fold }).map(async ([key, base64]) => {
      const bytes = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0))
      const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
      models[key] = loadStand(new Uint8Array(await new Response(stream).arrayBuffer()), poses[key])
    }),
  )
  theme()
  toggle.disabled = slider.disabled = false
  for (const button of buttons)
    button.onclick = () => {
      choose(button.dataset.design, 0, !reduced.matches)
      save()
    }
  toggle.onclick = () => {
    if (time >= duration(name)) time = 0
    play(!playing)
    save()
  }
  slider.oninput = () => {
    time = slider.valueAsNumber
    play(false)
    show()
  }
  slider.onchange = save
  window.addEventListener('openai:set_globals', (e) => restore(e.detail?.globals?.widgetState))
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', theme)
  choose('Shelf', 0, false)
  if (!restore(window.openai?.widgetState)) play(!reduced.matches)
}
start().catch(() => {
  find('[data-title]').textContent = 'Playback unavailable'
  find('[data-detail]').textContent = 'Use a recent browser or open one of the three videos.'
})
