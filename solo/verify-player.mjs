import { chromium } from 'playwright-core'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'

// Run after building the study. Use software WebGL on headless Linux machines.
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM || '/usr/bin/chromium',
  args: ['--enable-unsafe-swiftshader'],
})
try {
  const page = await browser.newPage({ offline: true, reducedMotion: 'reduce' })
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto(pathToFileURL('dist/player.html').href)
  const slider = page.locator('input')
  const view = page.locator('canvas')
  const seek = (t) =>
    slider.evaluate((el, t) => {
      el.value = t
      el.dispatchEvent(new Event('input'))
    }, t)
  await seek(3)
  const raised = await view.screenshot()
  await seek(9)
  assert.notDeepEqual(await view.screenshot(), raised)
  await seek(3)
  assert.deepEqual(await view.screenshot(), raised)
  await page.mouse.move(800, 320)
  await page.mouse.down()
  await page.mouse.move(980, 360, { steps: 5 })
  await page.mouse.up()
  assert.notDeepEqual(await view.screenshot(), raised)
  await page.getByText('Reset view').click()
  assert.deepEqual(await view.screenshot(), raised)
  await page.keyboard.press('ArrowRight')
  assert.equal(await slider.inputValue(), '3.75')
  await page.getByRole('button', { name: 'Play' }).click()
  await page.waitForFunction(() => Number(document.querySelector('input').value) > 3.8)
  await page.getByRole('button', { name: 'Pause' }).click()
  assert.deepEqual(errors, [])
  console.log('Offline WebGL playback, seek, orbit, reset and keyboard checks passed.')
} finally {
  await browser.close()
}
