import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { compile } from './score.mjs'

test('the 16-count study has 22 finite unit targets over 12 seconds', () => {
  const score = compile(readFileSync('examples/study.score','utf8'))
  assert.equal(score.events.length, 22)
  assert.equal(score.seconds, 12)
  for (const e of score.events) assert.ok(Math.abs(Math.hypot(...e.vector)-1) < 1e-8)
})

test('LED staff geometry and text give the same targets, timing and side', () => {
  const a = compile(readFileSync('examples/open.lbn', 'utf8'), true)
  const b = compile('1 2 L.arm left middle\n1 2 R.arm right middle\n3 2 L.arm place low\n3 2 R.arm place low')
  const targets = s => s.events.map(({ limb, vector, start, end }) => [limb, vector, start, end])
  assert.deepEqual(targets(a), targets(b))
  assert.equal(a.events[0].vector[0], 1)
  assert.equal(a.events[1].vector[0], -1)
  assert.equal(a.events[2].vector[1], -1)
})

test('changing one level raises only the selected arm', () => {
  const source = '1 1 L.arm forward middle\n1 1 R.arm right low'
  const a = compile(source), b = compile(source.replace('low','high'))
  assert.deepEqual(a.events[0], b.events[0])
  assert.ok(a.events[1].vector[1] < -.8 && b.events[1].vector[1] > .7)
})

test('unsupported directions, timing, overlaps and missing support are rejected', () => {
  for (const score of ['1 1 L.arm right high','1 -1 R.arm right low',
    '1 2 R.arm right low\n2 1 R.arm place high','1 1 R.leg right low\n2 1 L.leg left low'])
    assert.throws(() => compile(score), /Line/)
})
