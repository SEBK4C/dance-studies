import { chromium } from "playwright-core";
import { readFileSync, existsSync, mkdirSync } from "node:fs";
import { strict as assert } from "node:assert";
import { seconds, position } from "./shared.ts";
const base =
  process.argv[2] || new URL("dist/index.html", import.meta.url).href;
const { cues, stamps, cast } = JSON.parse(
  readFileSync("dist/edition.json", "utf8"),
);
for (let b = 0; b < 270; b += 0.125) {
  for (const music of [true, false])
    assert(
      Math.abs(position(seconds(b, music, stamps), music, stamps) - b) < 1e-8,
    );
  const c = cues.findLast((c) => c.start <= b);
  assert.deepEqual(
    c.blocks
      .filter((r) => r.start <= b && r.start + r.length > b)
      .flatMap((r) => r.ids)
      .sort(),
    cast,
  );
}
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM || "/usr/bin/chromium",
  args: ["--disable-dev-shm-usage"],
});
mkdirSync("proof", { recursive: true });
const errors = [];
try {
  for (const width of [1440, 390, 320, 768, 1024]) {
    const p = await browser.newPage({
      viewport: { width, height: width > 1100 ? 900 : 844 },
    });
    p.on("pageerror", (e) => errors.push(String(e)));
    p.on("response", (r) => {
      if (r.status() >= 400) errors.push([r.status(), r.url()]);
    });
    p.setDefaultTimeout(12000);
    await p.goto(base, { waitUntil: "domcontentloaded" });
    await p.waitForFunction(() =>
      document.querySelector("#live").textContent.includes("Two coils"),
    );
    await p.evaluate(() => document.fonts.ready);
    const snap = async (label) =>
      p.screenshot({ path: "proof/" + label + width + ".png" });
    await snap("home");
    const check = async () =>
      assert.equal(
        await p.evaluate(() => document.documentElement.scrollWidth),
        width,
        "overflow at " + width,
      );
    await check();
    assert.equal(await p.locator(".chapter").count(), 39);
    const urls = await p.evaluate(() => [
      ...new Set(
        [
          ...document.querySelectorAll(
            "a[href],img[src],video[src],image[href]",
          ),
        ].map((a) => a.getAttribute("href") || a.getAttribute("src")),
      ),
    ]);
    for (const url of urls) {
      if (url.startsWith("#"))
        assert(
          await p.evaluate((id) => !!document.getElementById(id), url.slice(1)),
          url,
        );
      else if (!url.startsWith("http")) assert(existsSync("dist/" + url), url);
    }
    if (width <= 390 || width === 1440) {
      await p.evaluate(() => document.querySelector("#watch").scrollIntoView());
      await p.waitForFunction(
        () => document.getElementById("film").readyState >= 1,
      );
      const seeked = () =>
        p.waitForFunction(() => {
          const v = document.querySelector("video");
          return !v.seeking && v.readyState >= 2;
        });
      await p.selectOption("#cue", "7x");
      await seeked();
      await snap("study");
      assert.match(await p.textContent("#live"), /E3/);
      await p.click('[data-mode="silent"]');
      await seeked();
      let facts = await p
        .locator("#film")
        .evaluate((v) => [v.currentTime, v.muted, v.duration]);
      assert(
        facts[1] &&
          Math.abs(facts[0] - 252.5) < 0.1 &&
          Math.abs(facts[2] - 337.5) < 0.1,
        JSON.stringify(facts),
      );
      await p.click('[data-mode="pulse"]');
      assert.equal(await p.locator("#film").evaluate((v) => v.muted), false);
      await p.selectOption("#who", "A4");
      await p.click("#next");
      await seeked();
      await p.click('[data-mode="music"]');
      await seeked();
      assert.match(await p.textContent("#live"), /Bar 204 /);
      assert.match(await p.textContent("#live"), /A4/);
      await p.locator("#film").evaluate((v) => v.play());
      await p.waitForFunction(
        () => document.getElementById("film").currentTime > 174.4,
      );
      await p.locator("#film").evaluate((v) => v.pause());
      await p.selectOption("#cue", "7x");
      await seeked();
      await p.click("#live a");
      await p.waitForSelector('[id="7x"][open]');
      await check();
      await snap("cue");
      await p.click('[id="7x"] .argument .crop');
      await snap("detail");
      await p.click("#zoom");
      await p.click("#close");
      await p.locator('[id="7x"] .entry button').first().click();
      await p.click('[data-page="9"]');
      await seeked();
      assert.match(await p.textContent("#live"), /fourths lead/);
      await p.selectOption("#cue", "9d");
      await seeked();
      await p.evaluate(() => document.querySelector("#watch").scrollIntoView());
      await snap("ending");
    }
    if (width === 1440) {
      for (const c of cues) {
        await p.selectOption("#cue", c.key);
        await p.waitForFunction(
          (s) => document.getElementById("live").textContent.includes(s),
          c.title,
        );
      }
      const all = await p.evaluate(() =>
        [...document.querySelectorAll(".gestures img")].map((i) =>
          i.getAttribute("src"),
        ),
      );
      assert.equal(new Set(all).size, 120);
      await p.evaluate(() => {
        for (const t of document.querySelectorAll("details")) t.open = true;
      });
      await check();
    }
    console.log(width, "passed");
    await p.close();
  }
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}
