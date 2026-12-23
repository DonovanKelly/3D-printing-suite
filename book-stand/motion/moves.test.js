import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { duration, frame, hinges, plans, shift } from './moves.js'
import { loadStand } from './render.js'

const poses = JSON.parse(readFileSync(new URL('../poses.json', import.meta.url)))
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-5, a + ' vs ' + b)
for (const name of Object.keys(plans)) {
  const { meshes } = loadStand(
    readFileSync(new URL('../' + name + '.glb', import.meta.url)),
    poses[name],
  )
  const full = duration(name)
  test(name + ' uses all stand meshes and reverses the same rigid motions', () => {
    const initial = frame(name, 0)
    assert.equal(meshes.length, Object.keys(poses[name].groups).length)
    for (const mesh of meshes) initial.poses[mesh.group].forEach((value, i) => near(value, shift()[i]))
    const order = new Set()
    for (let n = 0; n <= Math.round(24 * full); n++) {
      const time = (n * full) / Math.round(24 * full)
      const state = frame(name, time)
      const reverse = frame(name, full - time)
      if (state.part && !state.back) order.add(state.part)
      for (const [group, motion] of Object.entries(state.poses)) {
        near(motion[3] ** 2 + motion[4] ** 2, 1)
        motion.forEach((v, i) => near(v, reverse.poses[group][i]))
      }
    }
    assert.deepEqual([...order], plans[name])
    assert.deepEqual(frame(name, full).poses, initial.poses)
  })

  if (name !== 'Fold')
    test(name + ' releases each joint before moving sideways', () => {
      for (let t = 0; t < full; t += 1 / 60) {
        const { poses: p, screws, tool } = frame(name, t)
        assert.equal(screws, undefined)
        assert.equal(tool, undefined)
        const clears = (part, min) => {
          const [x, y] = p[part]
          if (x !== 0) assert.ok(y >= min, part + ' at ' + t)
        }
        clears('arm', 83)
        clears('post', name === 'Pack' ? 60 : 81)
        if (name === 'Pack') clears('stem', 81)
        for (const side of ['Left', 'Right']) {
          const [, height, forward] = p[side]
          if (forward > 0 && forward < 15) assert.ok(height >= 46)
          if (name === 'Pack') {
            const [x, y] = p[side + ' wing']
            if (Math.abs(x) > 0 && Math.abs(x) < 15) assert.ok(y >= 40)
            if (x || y) assert.ok(forward > 15)
          }
        }
      }
    })
  else
    test('Fold pivots about the actual screw pairs and ends at the stored CAD pose', () => {
      const end = frame(name, full / 2).poses
      for (const [group, [x, y, z, c, s]] of Object.entries(end)) {
        const matrix = [
          [1, 0, 0, x],
          [0, c, -s, y],
          [0, s, c, z],
          [0, 0, 0, 1],
        ]
        matrix.flat().forEach((v, i) => near(v, poses.Fold.matrices[group].flat()[i]))
      }
      for (const [part, h] of Object.entries(hinges)) {
        const pair = meshes.filter((m) => m.hinge === part)
        assert.deepEqual(pair.map((m) => m.index).sort(), [0, 1])
        for (const { points, index } of pair) {
          const ys = points.filter((_, i) => i % 3 === 1)
          assert.ok(Math.abs((Math.max(...ys) + Math.min(...ys)) / 2 - h.y - index * h.pitch) < 0.001)
        }
      }
      for (let t = 0; t < full; t += 1 / 24) {
        const s = frame('Fold', t)
        if (!s.part) continue
        const [, , , cos, sin] = s.poses[s.part]
        if (Math.abs(cos) > 1e-6 && Math.abs(sin) > 1e-6) {
          assert.equal(s.tool, undefined)
          assert.ok(s.screws.every((m) => m[0] > 0))
        }
      }
    })
}
