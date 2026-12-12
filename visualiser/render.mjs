import { execFileSync } from 'node:child_process'
import { resolve } from 'node:path'
import './build.mjs'

const hf = (...args) =>
  execFileSync(resolve('node_modules/.bin/hyperframes'), args, {
    cwd: 'dist/movie',
    stdio: 'inherit',
  })
hf('lint')
hf('check')
hf(
  'render',
  '--fps',
  '30',
  '--quality',
  'high',
  '--workers',
  '1',
  '--no-browser-gpu',
  '--output',
  resolve(process.argv[3] ?? 'dist/performance.mp4'),
)
