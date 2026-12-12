import { readFile } from 'node:fs/promises'
import { dirname, resolve } from 'node:path'
import { compile } from './score.mjs'

const models = ['mei', 'kai']
export async function loadShow(file) {
  const ensemble = /\.json$/i.test(file)
  const spec = ensemble
    ? JSON.parse(await readFile(file, 'utf8'))
    : { title: 'Solo study', cast: [{ name: 'Mei', model: 'mei', score: resolve(file) }] }
  if (!Array.isArray(spec.cast) || !spec.cast.length) throw Error('Expected a non-empty cast')
  const seen = new Set()
  const cast = []
  let bpm,
    beats = 0
  for (const [i, entry] of spec.cast.entries()) {
    const {
      name,
      model,
      score,
      x = (i - (spec.cast.length - 1) / 2) * 2.1,
      z = 0,
      facing = 0,
      delay = 0,
    } = entry
    if (!models.includes(model)) throw Error('Choose a model: ' + models.join(', '))
    if (typeof name !== 'string' || !name.trim() || seen.has(name))
      throw Error('Each performer needs a unique name')
    seen.add(name)
    if (![x, z, facing, delay].every(Number.isFinite) || delay < 0 || delay > 1024)
      throw Error(name + ': invalid placement or delay')
    if (typeof score !== 'string' || (!/\.(score|lbn)$/i.test(score) && ensemble))
      throw Error(name + ': expected a .score or .lbn file')
    const part = compile(
      await readFile(resolve(dirname(file), score), 'utf8'),
      /\.lbn$/i.test(score),
    )
    bpm ??= part.bpm
    if (part.bpm !== bpm) throw Error(name + ': all scores must use the same tempo')
    for (const e of part.events) {
      e.start += delay
      e.end += delay
    }
    beats = Math.max(beats, part.beats + delay)
    cast.push({ name, model, x, z, facing, events: part.events, bpm })
  }
  return { title: String(spec.title ?? 'Ensemble'), cast, bpm, beats, seconds: (beats * 60) / bpm }
}
