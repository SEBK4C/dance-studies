import { readFileSync } from 'node:fs'
import vm from 'node:vm'

// The 2013 scripts share a classic-script global scope. Only trusted, checked-in
// sources execute here. Scores are parsed as data and never evaluated.
function lintel() {
  const c = vm.createContext({ sin: Math.sin, cos: Math.cos })
  for (const name of ['laban.utils', 'laban.constants', 'laban.variables', 'laban']) {
    const file = new URL('./src/scripts/' + name + '.js', import.meta.url)
    vm.runInContext(readFileSync(file, 'utf8'), c, { filename: file.pathname })
    // The old framebuffer would allocate millions of arrays. We sample one pose.
    if (name === 'laban.constants') c.FMAX = 1
  }
  return Object.assign(c, { doub1: 1, tolr: 1e-10, dofig: c.MAN, st: 0,
    hold: c.NO, rise: c.MED, mspace: false, lgetout() { throw Error('Unsupported LINTEL direction') } })
}

const directions = [null, 'forward', 'right-forward', 'right', 'right-back',
  'back', 'back', 'left-back', 'left', 'left-forward', 'forward', 'place']
const levels = ['low', 'middle', 'high']
const columns = { 'L.arm': -5, 'L.leg': -3, 'R.leg': 3, 'R.arm': 5 }
function fail(line, reason) { throw Error('Line ' + line + ': ' + reason) }

function parse(text, led, c) {
  let bpm = 80
  const staff = [], records = []
  for (const [index, raw] of text.split(/\r?\n/).entries()) {
    const line = index + 1
    const row = raw.split('#')[0].trim()
    if (!row) continue
    const fields = row.split(/\s+/)
    if (led) {
      const [menu, i, x, y, s, w, h, shade] = fields
      if (fields.length !== 8 || !fields.slice(1,7).every(n => Number.isSafeInteger(+n)))
        fail(line, 'expected an LED record')
      if (menu === 'Stav') { staff.push(+x); continue }
      if (menu !== 'Dirn' || +w <= 0) fail(line, 'only Stav and Dirn supported')
      records.push({ line, i: +i, x: +x, w: +w, y: +y, h: +h, d: 'LMH'.indexOf(shade) })
    } else {
      if (fields[0] === 'bpm' && fields.length === 2) {
        bpm = +fields[1]
        if (!(bpm >= 20 && bpm <= 300)) fail(line, 'tempo must be 20–300 bpm')
        continue
      }
      const [count, beats, limb, dir, level] = fields
      if (fields.length !== 5 || !Object.hasOwn(columns, limb)) fail(line, 'expected count beats limb direction level')
      const col = columns[limb]
      const i = col < 0 ? directions.lastIndexOf(dir) : directions.indexOf(dir)
      records.push({ line, i, x: 120 + (col - Math.sign(col) / 2) * c.STEP - 5, w: 10,
        y: (+count - 1) * c.lbn_ppb, h: +beats * c.lbn_ppb, d: levels.indexOf(level) })
    }
  }
  if (led && (staff.length !== 3 || new Set(staff).size !== 3)) throw Error('Expected three distinct Stav lines')
  if (!records.length || records.length > c.LMAX) throw Error('Expected 1–5000 gestures')
  c.lbn = records
  c.nlabs = records.length
  c.lcolx(led ? staff.sort((a,b) => a-b)[1] : 120)
  return bpm
}

// Read the actual NUDES bendto generated for each shoulder or hip. Apply its
// axis-angle transform to a downward limb. Three.js faces +Z, so mirror X.
function target(c, event) {
  const { line, limb, i, d, start, end } = event
  const leg = limb.endsWith('leg')
  if (leg && (i === 11 && d !== 0 || d === 2)) fail(line, 'use low place or a low/middle leg gesture')
  Object.assign(c, { output: '', jm: c.Dirn, ji: i, jd: d, jc: columns[limb],
    jb: c.STRAIGHT, fstart: start, fend: end, fhalf: (start + end)/2, frange: end - start })
  if (leg) c.lleggesture()
  else c.ldoarms()
  if (leg && /call\s+\S+\s+\S+\s+close/.test(c.output)) return [0,-1,0]
  const command = c.output.split('\n').find(row => /bendto\s+(?:[lr]uarm|bthigh)\s/.test(row))
  if (!command) fail(line, 'missing limb rotation ' + c.output)
  const angles = command.trim().split(/\s+/).slice(-3).map(v => Number(v) * Math.PI / 180)
  c.mkquat(0, ...angles)
  const matrix = c.get2DArray(3)
  c.rotget(matrix, c.get2DArray(3), 0)
  return [matrix[0][1], -matrix[1][1], -matrix[2][1]]
}

export function compile(text, led = false) {
  const c = lintel()
  const bpm = parse(text, led, c)
  const events = [], last = {}
  let beats = 0
  for (const [j, rec] of c.lbn.sort((a,b) => a.y-b.y).entries()) {
    const { line, i, d, y, h } = rec
    const limb = Object.keys(columns).find(key => columns[key] === rec.c)
    const start = y / c.lbn_ppb, end = (y + h) / c.lbn_ppb
    if (!limb || d < 0 || !directions[i] || (rec.c < 0 ? [1,3,5] : [6,8,10]).includes(i))
      fail(line, 'unsupported column, direction or level for this limb')
    if (!(start >= 0 && end > start && end <= 1024)) fail(line, 'invalid timing')
    if (last[limb] > start + 1e-9) fail(line, 'overlapping gestures on ' + limb)
    last[limb] = end
    const e = { line, limb, i, d, start, end, dir: directions[i], level: levels[d] }
    c.j = j
    e.vector = target(c, e)
    events.push(e)
    beats = Math.max(end, beats)
  }
  let lifted
  for (const e of events.filter(e => e.limb.endsWith('leg'))) {
    if (lifted && lifted.limb !== e.limb && (lifted.i !== 11 || lifted.end > e.start))
      fail(e.line, 'return the other leg to low place first')
    lifted = e
  }
  return { bpm, beats, seconds: beats * 60 / bpm, events }
}
