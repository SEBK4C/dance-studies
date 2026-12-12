import { stage } from './scene.mjs'
const { score, assets } = window.performanceData
const get = (id) => document.getElementById(id)
async function start() {
  let requestedTime = 0
  if (MOVIE)
    window.addEventListener('hf-seek', (e) => {
      requestedTime = e.detail.time
    })
  const dancer = await stage(document.querySelector('canvas'), score, assets, MOVIE)
  get('status').hidden = true
  get('title').textContent = score.title
  const time = (t) => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0')
  const slider = document.querySelector('input')
  slider.max = score.seconds
  get('total').textContent = ' / ' + Math.ceil(score.beats)
  get('tempo').textContent = score.bpm + ' bpm'
  get('duration').textContent = time(score.seconds)
  let seconds = 0
  const rows = score.cast.map((track, i) => {
    const row = document.createElement('div')
    row.className = 'track'
    row.dataset.model = track.model
    const toggle = document.createElement('button')
    toggle.textContent = track.name
    toggle.title = 'Show or hide ' + track.name
    toggle.setAttribute('aria-pressed', 'true')
    toggle.onclick = () => {
      const visible = toggle.getAttribute('aria-pressed') !== 'true'
      toggle.setAttribute('aria-pressed', String(visible))
      dancer.show(i, visible)
    }
    const cue = document.createElement('span')
    row.append(toggle, cue)
    get('cues').append(row)
    return cue
  })

  function seek(t) {
    seconds = Math.max(0, Math.min(score.seconds, t))
    const beat = (seconds * score.bpm) / 60
    const at = Math.max(0, Math.min(beat, score.beats - 1e-8))
    score.cast.forEach((track, i) => {
      const text =
        track.events
          .filter((e) => e.start <= at && e.end > at)
          .map((e) => e.limb + ' ' + e.dir + ' ' + e.level)
          .join(' · ') || 'Hold'
      if (rows[i].textContent !== text) rows[i].textContent = text
    })
    get('beat').textContent = String(1 + Math.floor(at)).padStart(2, '0')
    get('clock').textContent = time(seconds)
    slider.value = seconds
    get('fill').style.transform = 'scaleX(' + seconds / score.seconds + ')'
    dancer.seek(seconds)
  }
  seek(requestedTime)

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
}
const ready = start().catch((error) => {
  get('status').hidden = false
  get('status').textContent = 'Unable to load 3D stage. ' + error.message
  throw error
})
if (MOVIE) {
  window.__hf ??= {}
  window.__hf.buildReady ??= {}
  window.__hf.buildReady.dancers = ready
}
