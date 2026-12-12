import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { gunzipSync } from 'node:zlib'
import { Bone, Group, Vector3 } from 'three'
import { rig } from './player/rig.mjs'
import { loadShow } from './ensemble.mjs'
import { compile } from './score.mjs'

// Read the real joints from the GLB JSON chunk without needing an image
// decoder or graphics context. The browser test exercises the skinned meshes.
function skeleton(model) {
  const glb = gunzipSync(readFileSync('models/' + model + '.glb.gz'))
  assert.equal(glb.toString('ascii', 0, 4), 'glTF')
  const data = JSON.parse(glb.toString('utf8', 20, 20 + glb.readUInt32LE(12)))
  const root = new Group()
  const bones = data.nodes.map((node) => {
    const bone = new Bone()
    bone.name = node.name
    if (node.translation) bone.position.fromArray(node.translation)
    return bone
  })
  for (const id of data.skins[0].joints) {
    const node = data.nodes[id]
    assert.ok(!node.rotation && !node.scale && !node.matrix)
    for (const child of node.children ?? []) bones[id].add(bones[child])
  }
  root.add(bones[data.skins[0].skeleton])
  const move = rig(root)
  return { move, point: (name) => root.getObjectByName(name).getWorldPosition(new Vector3()) }
}

test('the duet holds both support feet still on the actual rigs for every frame', async () => {
  const show = await loadShow('examples/duet.json')
  assert.equal(show.seconds, 12)
  assert.equal(show.cast.length, 2)
  for (const track of show.cast) {
    const { move, point } = skeleton(track.model)
    const start = ['foot_l', 'foot_r', 'ball_l', 'ball_r'].map(point)
    let previous
    for (let frame = 0; frame <= 360; frame++) {
      const t = frame / 30
      move(track, t)
      const feet = ['foot_l', 'foot_r', 'ball_l', 'ball_r'].map(point)
      const free =
        track.model === 'mei'
          ? [t > 1.5 && t < 4.5, (t > 4.5 && t < 7.5) || (t > 7.5 && t < 10.5)]
          : [t > 5.25 && t < 9.75, t > 2.25 && t < 5.25]
      for (const [i, p] of feet.entries()) {
        if (!free[i % 2]) assert.ok(p.distanceTo(start[i]) < 1e-6, track.name + ' drift at ' + t)
        if (previous) assert.ok(p.distanceTo(previous[i]) < 0.08, track.name + ' jumped at ' + t)
      }
      previous = feet
    }
    move(track, track.model === 'mei' ? 9 : 8.25)
    assert.ok(point(track.model === 'mei' ? 'foot_r' : 'foot_l').y > 0.7)
  }
})

test('model instances have independent wrists and repeatable seeks', () => {
  for (const model of ['mei', 'kai']) {
    const lead = skeleton(model),
      echo = skeleton(model)
    const source = '1 1 L.arm forward middle\n1 1 R.arm right low'
    const low = compile(source),
      high = compile(source.replace('low', 'high'))
    lead.move(low, 0.75)
    echo.move(low, 0.75)
    const before = lead.point('hand_r'),
      left = lead.point('hand_l')
    lead.move(high, 0.75)
    assert.ok(lead.point('hand_r').y - before.y > 0.6)
    assert.ok(lead.point('hand_l').distanceTo(left) < 1e-6)
    assert.deepEqual(echo.point('hand_r'), before)
    lead.move(low, 0.75)
    assert.deepEqual(lead.point('hand_r'), before)
  }
})

test('a three-person canon can mix text and LED and delay repeated models', async (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'ensemble-'))
  t.after(() => rmSync(dir, { recursive: true, force: true }))
  const file = join(dir, 'cast.json')
  const write = (cast) => writeFileSync(file, JSON.stringify({ cast }))
  const first = { name: 'One', model: 'mei', score: resolve('examples/open.lbn') }
  const second = { name: 'Two', model: 'kai', score: resolve('examples/study.score') }
  write([first, second, { ...first, name: 'Three', delay: 14 }])
  const { cast, seconds } = await loadShow(file)
  assert.equal(seconds, 13.5)
  assert.deepEqual(
    cast.map((p) => p.x),
    [-2.1, 0, 2.1],
  )
  assert.deepEqual(
    cast.map((p) => p.events[0].start),
    [0, 0, 14],
  )
  write([first, first])
  await assert.rejects(loadShow(file), /unique name/)
  write([first, { ...second, model: 'other' }])
  await assert.rejects(loadShow(file), /model/)
  write([first, { ...second, delay: -1 }])
  await assert.rejects(loadShow(file), /delay/)
  writeFileSync(join(dir, 'slow.score'), 'bpm 60\n1 1 R.arm right high')
  write([first, { ...second, score: 'slow.score' }])
  await assert.rejects(loadShow(file), /tempo/)
})

test('standalone solo and LED files still compile as single-person scenes', async () => {
  for (const file of ['examples/open.lbn', 'examples/study.score']) {
    const show = await loadShow(file)
    assert.equal(show.cast.length, 1)
    assert.deepEqual(
      show.cast[0].events,
      compile(readFileSync(file, 'utf8'), file.endsWith('lbn')).events,
    )
  }
})
