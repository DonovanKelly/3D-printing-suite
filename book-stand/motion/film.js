// Run from book-stand. Use FFMPEG to select an ffmpeg binary with libx264.
import { createCanvas } from '@napi-rs/canvas'
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { spawn } from 'node:child_process'
import { once } from 'node:events'
import { plans, frame, summary, duration } from './moves.js'
import { createView, loadStand, jointTitle } from './render.js'

const poses = JSON.parse(readFileSync('poses.json'))
const colors = {
  rail: '#94a9b5',
  joint: '#17575c',
  splice: '#2a8885',
  light: '#208780',
  grip: '#ed812d',
  steel: '#d3e2e4',
  key: '#3064d4',
  active: '#ed8237',
  grid: '#3867661b',
}
const width = 1440,
  height = 810,
  fps = 24
const page = createCanvas(width, height)
const scene = createView(createCanvas(1650, 1350), colors)
const close = createView(createCanvas(732, 432), colors)
const ctx = page.getContext('2d')
const ink = '#142f36',
  teal = '#116762',
  muted = '#496368',
  paper = '#f1f5f2'
const font = 'DejaVu Sans'

function line(text, x, y, size, color = ink, bold = false) {
  ctx.font = (bold ? 'bold ' : '') + size + 'px "' + font + '"'
  ctx.fillStyle = color
  ctx.fillText(text, x, y)
}
function rect(x, y, w, h, radius, color) {
  ctx.beginPath()
  ctx.roundRect(x, y, w, h, radius)
  ctx.fillStyle = color
  ctx.fill()
}
function caption(text) {
  let row = '',
    y = 337
  ctx.font = '23px "' + font + '"'
  for (const word of text.split(' ')) {
    if (ctx.measureText((row + ' ' + word).trim()).width > 390) {
      line(row, 52, y, 23, muted)
      row = ''
      y += 32
    }
    row += (row ? ' ' : '') + word
  }
  line(row, 52, y, 23, muted)
}
function draw(meshes, s) {
  ctx.fillStyle = paper
  ctx.fillRect(0, 0, width, height)
  ctx.fillStyle = '#ffffff'
  ctx.fillRect(0, 0, 462, height)
  ctx.imageSmoothingEnabled = true
  ctx.imageSmoothingQuality = 'high'
  const main = scene(meshes, s)
  ctx.drawImage(main, 493, 2, 913, 747)
  line('BOOK SCANNING STAND', 52, 62, 18, teal, true)
  line(s.name, 49, 140, 64, ink, true)
  line(summary[s.name], 52, 182, 23, muted)
  rect(52, 210, 366, 2, 1, '#dae6e3')
  const fold = s.name === 'Fold'
  const phase = s.back ? (fold ? 'UNFOLD' : 'REASSEMBLE') : fold ? 'FOLD' : 'TAKE APART'
  line(
    s.part
      ? phase + '    /    ' + s.step + ' of ' + plans[s.name].length
      : s.apart
        ? fold
          ? 'FOLDED'
          : 'EXPLODED VIEW'
        : s.back
          ? 'ASSEMBLED'
          : 'BEFORE YOU START',
    52,
    255,
    18,
    teal,
    true,
  )
  line(s.title, 51, 297, s.title.length > 19 ? 28 : 31, ink, true)
  caption(s.detail)
  ctx.save()
  rect(52, 433, 366, 216, 17, '#e6efec')
  ctx.clip()
  ctx.drawImage(close(meshes, s, true), 52, 433, 366, 216)
  ctx.restore()
  const partName = jointTitle(s)
  line(partName, 52, 682, 20, ink, true)
  if (s.part) {
    rect(289, 668, 13, 13, 6.5, colors.active)
    line('Active part', 311, 681, 18, muted)
  }
  line('17 in setting', 52, 759, 18, muted)
  line('CAD motion study', 245, 759, 18, muted)
  const x = 535,
    right = 1360,
    y = 758
  rect(x, y, right - x, 5, 2.5, '#cbdcd6')
  rect(x, y, Math.max(1, ((right - x) * s.time) / s.duration), 5, 2.5, teal)
  for (const pos of [x, (right + x) / 2, right]) rect(pos - 2, y - 3, 4, 11, 2, muted)
  const head = x + ((right - x) * s.time) / s.duration
  rect(head - 8, y - 6, 16, 16, 8, teal)
  line(fold ? 'Fold' : 'Take apart', x, 740, 17, s.back ? muted : teal, !s.back)
  ctx.textAlign = 'right'
  line(fold ? 'Unfold' : 'Reassemble', right, 740, 17, s.back ? teal : muted, s.back)
  ctx.textAlign = 'left'
}

async function encode(name, sampleDirectory) {
  const meshes = loadStand(readFileSync(name + '.glb'), poses[name])
  if (sampleDirectory) {
    mkdirSync(sampleDirectory, { recursive: true })
    const times =
      name === 'Fold'
        ? [0, 2, 4.5, 7.7, 10.2, 18.8, 21, 32.2]
        : [0, 2.4, 3.8, 4.9, 7.45, 10.1, 12.3, 14.9, 16.8, duration(name) / 2, duration(name) - 3]
    for (const t of times) {
      draw(meshes, frame(name, t))
      writeFileSync(sampleDirectory + '/' + name + '-' + t + '.png', page.toBuffer('image/png'))
    }
    return
  }
  const proc = spawn(
    process.env.FFMPEG || 'ffmpeg',
    [
      '-hide_banner',
      '-loglevel',
      'error',
      '-y',
      '-f',
      'rawvideo',
      '-pix_fmt',
      'rgba',
      '-s',
      width + 'x' + height,
      '-r',
      String(fps),
      '-i',
      'pipe:0',
      '-an',
      '-c:v',
      'libx264',
      '-preset',
      'veryfast',
      '-crf',
      '16',
      '-pix_fmt',
      'yuv420p',
      '-movflags',
      '+faststart',
      'motion/' + name + '.mp4',
    ],
    { stdio: ['pipe', 'inherit', 'inherit'] },
  )
  const finish = once(proc, 'exit')
  const frames = Math.round(fps * duration(name))
  for (let i = 0; i < frames; i++) {
    draw(meshes, frame(name, (i * duration(name)) / (frames - 1)))
    if (!proc.stdin.write(page.data())) await once(proc.stdin, 'drain')
    if (i % 240 === 0) console.log(name, i, 'of', frames)
  }
  proc.stdin.end()
  const [code] = await finish
  if (code !== 0) throw Error('ffmpeg exit ' + code)
}

for (const name of Object.keys(plans)) await encode(name, process.argv[2])
