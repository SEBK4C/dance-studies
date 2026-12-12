import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { Vector3 } from 'three'
import { pose } from './player/pose.mjs'
import { compile } from './score.mjs'

const study = compile(readFileSync('examples/study.score', 'utf8'))

test('a single level change moves the right wrist only, leaving support unchanged', () => {
  const script = '1 1 L.arm forward middle\n1 1 R.arm right low'
  const a = pose(compile(script), 0.75)
  const b = pose(compile(script.replace('low', 'high')), 0.75)
  assert.ok(b.R.wrist.y - a.R.wrist.y > 0.8)
  assert.deepEqual(a.L.wrist, b.L.wrist)
  for (const id of ['L', 'R']) assert.deepEqual(a[id].ankle, b[id].ankle)
})

test('same pose after seeking forward and back, including a half turn', () => {
  const script = compile('1 2 R.arm place high')
  const before = pose(script, 0.75)
  assert.ok(before.R.wrist.x < -0.7)
  assert.ok(pose(script, 1.5).R.wrist.y > 1.9)
  assert.deepEqual(pose(script, 0.75), before)
  const first = pose(study, 0),
    last = pose(study, 12)
  for (const id of ['L', 'R'])
    for (const [key, value] of Object.entries(first[id]))
      if (value.isVector3) assert.ok(value.distanceTo(last[id][key]) < 1e-10)
})

test('both support legs stay planted and all bones keep their lengths throughout the study', () => {
  const lengths = [
    ['shoulder', 'elbow', 0.3],
    ['elbow', 'wrist', 0.265],
    ['hip', 'knee', 0.445],
    ['knee', 'ankle', 0.433],
  ]
  let last
  for (let frame = 0; frame <= 360; frame++) {
    const t = frame / 30
    const p = pose(study, t)
    for (const id of ['L', 'R']) {
      const part = p[id]
      for (const [a, b, length] of lengths)
        assert.ok(Math.abs(part[a].distanceTo(part[b]) - length) < 1e-8, frame + ' ' + id + ' ' + b)
      const free = id === 'L' ? t > 1.5 && t < 4.5 : (t > 4.5 && t < 7.5) || (t > 7.5 && t < 10.5)
      if (!free) assert.deepEqual(part.ankle, new Vector3(id === 'L' ? 0.113 : -0.113, 0.075, 0))
      assert.ok(part.ankle.y >= 0.075)
      if (last)
        for (const key of ['wrist', 'elbow', 'knee', 'ankle'])
          assert.ok(part[key].distanceTo(last[id][key]) < 0.06, frame + ' jumped at ' + key)
    }
    last = p
  }
  assert.ok(pose(study, 3).L.ankle.y > 0.2)
  assert.ok(pose(study, 9).R.ankle.y > 0.9)
})
