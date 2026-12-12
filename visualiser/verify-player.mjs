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
  await page.waitForSelector('#status', { state: 'hidden' })
  const slider = page.locator('input')
  const view = page.locator('canvas')
  const seek = (t) =>
    slider.evaluate((el, t) => {
      el.value = t
      el.dispatchEvent(new Event('input'))
    }, t)
  await seek(3)
  const raised = await view.screenshot()
  if ((await page.locator('.track').count()) === 2) {
    // At 3s the dancers occupy separate halves. Crop out all HTML controls.
    const crop = (x) => page.screenshot({ clip: { x, y: 92, width: 440, height: 480 } })
    const left = await crop(90),
      right = await crop(750)
    const toggles = page.locator('.track button')
    await toggles.first().click()
    assert.ok(!(await crop(90)).equals(left))
    assert.ok((await crop(750)).equals(right))
    await toggles.first().click()
    await toggles.last().click()
    assert.ok((await crop(90)).equals(left))
    assert.ok(!(await crop(750)).equals(right))
    await toggles.last().click()
  }
  await seek(9)
  assert.ok(!(await view.screenshot()).equals(raised))
  await seek(3)
  assert.ok((await view.screenshot()).equals(raised))
  await page.mouse.move(800, 320)
  await page.mouse.down()
  await page.mouse.move(980, 360, { steps: 5 })
  await page.mouse.up()
  assert.ok(!(await view.screenshot()).equals(raised))
  await page.getByText('Reset view').click()
  // Move off the button before comparing pixels along the canvas edge.
  await page.mouse.move(0, 0)
  assert.ok((await view.screenshot()).equals(raised))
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
