import test from 'node:test'
import assert from 'node:assert/strict'
import { framing } from './src/fit.js'

const sample = { stop: 17, page: 2, width: 17, depth: 11, span: 16 }

test('the page height reduces the lens distance', () => {
  assert.deepEqual(framing(sample), {
    gap: 15,
    frameWidth: 20,
    frameDepth: 15,
    border: 1.5,
    suggested: 17,
  })
  assert.equal(framing({ ...sample, page: 3 }).suggested, 18)
  assert.equal(framing({ ...sample, page: 1.25 }).suggested, 17)
})

test('a narrow camera view or tall page can require extra height', () => {
  assert.equal(framing({ ...sample, span: 12 }).suggested, 20)
  assert.equal(framing({ ...sample, span: 12, width: 12, depth: 12 }).suggested, 20)
  const tight = framing({ ...sample, span: 10, stop: 21 })
  assert.ok(tight.border < 0 && tight.suggested > 21)
})

test('the suggested stop is the lowest that preserves both distances', () => {
  for (let page = 0.25; page <= 3; page += 0.25) {
    for (let span = 8; span <= 24; span += 0.5) {
      const params = { ...sample, page, span }
      const stop = framing(params).suggested
      const at = framing({ ...params, stop })
      const below = framing({ ...params, stop: stop - 1 })
      assert.ok(at.gap >= 15 && at.border >= 0.5 - 1e-8)
      assert.ok(below.gap < 15 || below.border < 0.5)
    }
  }
})
