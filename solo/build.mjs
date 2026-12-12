import { readFile, mkdir, writeFile, copyFile } from 'node:fs/promises'
import { build } from 'esbuild'
import { compile } from './score.mjs'

const file = process.argv[2] ?? 'examples/study.score'
const score = compile(await readFile(file, 'utf8'), /\.lbn$/i.test(file))
const html = await readFile('player/index.html', 'utf8')
await mkdir('dist/movie/assets', { recursive: true })
for (const movie of [false, true]) {
  const bundle = await build({
    entryPoints: ['player/app.mjs'],
    bundle: true,
    minify: true,
    write: false,
    define: { SCORE: JSON.stringify(score), MOVIE: String(movie) },
  })
  const output = movie ? 'dist/movie/index.html' : 'dist/player.html'
  const script = bundle.outputFiles[0].text
  let tags = `<script>${script}</script>`
  if (movie) {
    await copyFile('node_modules/gsap/dist/gsap.min.js', 'dist/movie/assets/gsap.min.js')
    await writeFile('dist/movie/assets/dancer.min.js', script)
    tags = `<script src="assets/gsap.min.js"></script>
    <script src="assets/dancer.min.js"></script>
    <script>
    const tl = gsap.timeline({paused:true})
    tl.to({t:0},{t:1,duration:${score.seconds},ease:"none"})
    window.__timelines = window.__timelines || {}
    window.__timelines["main"] = tl
    </script>`
  }
  const timing = movie
    ? `class="movie" data-composition-id="main" data-start="0"
    data-duration="${score.seconds}" data-width="1920" data-height="1080"`
    : ''
  await writeFile(
    output,
    html.replace('CLASS_AND_TIMING', timing).replace('<script>PLAYER_JS</script>', () => tags),
  )
  console.log(output, score.seconds + ' s')
}
