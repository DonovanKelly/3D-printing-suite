import { test } from 'node:test'
import assert from 'node:assert/strict'
import { W, wall, kitchen } from './src/model.js'
import { K, L, sinkRun, cookRun, pantryStart, walkable } from './src/layout.js'

test('Both kitchen runs fit the same walls and line up with the fixtures', () => {
  assert.ok(Math.abs(sinkRun.length - cookRun.length) < 1e-6)
  assert.equal(K.window.center, sinkRun.sink.center)
  assert.ok(K.door.start + K.door.width < cookRun.entry.width)
  assert.ok(K.opening.start + K.opening.width < K.d - K.depth)
})

test('Laundry units and shelves fit their respective walls', () => {
  assert.ok(L.tower.w <= L.dryer.x)
  assert.ok(L.dryer.x + L.dryer.w <= L.washer.x)
  assert.ok(L.washer.x + L.washer.w <= L.w)
  assert.ok(L.window.center + L.window.width / 2 < pantryStart)
  assert.ok(L.door.start + L.door.width < L.passage)
  assert.ok(L.pantry.heights.every((h, i, a) => h > (i ? a[i - 1] : L.pantry.h)))
})

test('A continuous walk connects dining, the range aisle and the laundry door', () => {
  const path = [
    [W - 0.6, 1.9],
    [K.x + 1, 1.9],
    [K.x + 1, 2.05],
    [K.x + 2.9, 2.05],
    [K.x + 2.9, 1.92],
    [L.x + 0.6, 1.92],
    [L.x + 0.6, L.d - 0.2],
  ]
  for (let i = 1; i < path.length; i++) {
    const [x, z] = path[i - 1]
    const [tx, tz] = path[i]
    for (let j = 0; j <= 100; j++) {
      assert.ok(walkable(x + ((tx - x) * j) / 100, z + ((tz - z) * j) / 100))
    }
  }
})

test('Walls, appliances and visible island block movement', () => {
  assert.equal(walkable(W + wall / 2, kitchen.z - 0.3), false)
  assert.equal(walkable(L.x - wall / 2, K.opening.start - 0.3), false)
  assert.equal(walkable(L.x + L.washer.x + 0.2, 0.44), false)
  assert.equal(walkable(L.x + L.passage + 0.2, L.step + 0.2), false)
  assert.equal(walkable(K.x + K.cart.x + 0.25, K.cart.z + 0.2), false)
  assert.equal(walkable(K.x + K.cart.x + 0.25, K.cart.z + 0.2, false), true)
})
