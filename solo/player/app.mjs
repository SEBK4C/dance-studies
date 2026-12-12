import { stage } from './scene.mjs'
const score = SCORE
const get = (id) => document.getElementById(id)
const dancer = stage(document.querySelector('canvas'), score, MOVIE)
const time = (t) => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0')
const slider = document.querySelector('input')
slider.max = score.seconds
get('total').textContent = ' / ' + Math.ceil(score.beats)
get('tempo').textContent = 'Solo study · ' + score.bpm + ' bpm'
get('duration').textContent = time(score.seconds)
let seconds = 0,
  lastCues

function seek(t) {
  seconds = Math.max(0, Math.min(score.seconds, t))
  const beat = (seconds * score.bpm) / 60
  const at = Math.max(0, Math.min(beat, score.beats - 1e-8))
  const cues = score.events.filter((e) => e.start <= at && e.end > at)
  const key = cues.map((e) => e.line).join(',')
  if (key !== lastCues) {
    lastCues = key
    get('cues').replaceChildren()
    for (const e of cues) {
      const row = document.createElement('div')
      row.className = 'row'
      const name = document.createElement('b')
      name.textContent = e.limb
      row.append(name, e.dir + ' · ' + e.level)
      get('cues').append(row)
    }
    if (!cues.length) get('cues').textContent = 'Hold'
  }
  get('beat').textContent = String(1 + Math.floor(at)).padStart(2, '0')
  get('clock').textContent = time(seconds)
  slider.value = seconds
  get('fill').style.transform = 'scaleX(' + seconds / score.seconds + ')'
  dancer.seek(seconds)
}
seek(0)

if (MOVIE) {
  window.addEventListener('hf-seek', (e) => seek(e.detail.time))
} else {
  let playing = false,
    start,
    frame
  function loop(now) {
    if (!playing) return
    seek(((now - start) / 1000) % score.seconds)
    frame = requestAnimationFrame(loop)
  }
  function play(run) {
    playing = run
    cancelAnimationFrame(frame)
    if (run) {
      start = performance.now() - seconds * 1000
      frame = requestAnimationFrame(loop)
    }
    get('play').setAttribute('aria-label', run ? 'Pause' : 'Play')
    get('icon').setAttribute('d', run ? 'M2 0H6V16H2ZM10 0H14V16H10Z' : 'M3 0L16 8 3 16Z')
  }
  get('play').onclick = () => play(!playing)
  get('reset').onclick = dancer.reset
  slider.oninput = () => {
    play(false)
    seek(+slider.value)
  }
  window.addEventListener('keydown', (e) => {
    if (e.code === 'Space' && e.target.tagName !== 'BUTTON') {
      e.preventDefault()
      play(!playing)
    }
    if (['ArrowLeft', 'ArrowRight'].includes(e.code)) {
      e.preventDefault()
      play(false)
      seek(seconds + (e.code === 'ArrowRight' ? 60 : -60) / score.bpm)
    }
  })
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) play(true)
}
