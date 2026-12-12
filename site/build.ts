import { Effect } from "effect";
import { build } from "esbuild";
import { marked } from "marked";
import {
  readFile,
  writeFile,
  copyFile,
  mkdir,

  rm,
} from "node:fs/promises";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { notes, sheets } from "./notes.ts";
import {
  pad,
  stamp,
  bars,
  windowImage,
  crop,
  type Edition,
  type Cue,
  type Role,
} from "./shared.ts";
const run = promisify(execFile);
const repo = "https://github.com/SEBK4C/dance-studies";
const link = (path: string, title: string) =>
  `<a href="${repo}/tree/main/${path}">${title}</a>`;
const io = <T>(fn: () => Promise<T>) => Effect.tryPromise(fn);
const load = (file: string) => io(() => readFile(file, "utf8"));
const dest = "dist/";
const copy = (from: string, to: string) => io(() => copyFile(from, dest + to));
const command = (name: string, args: string[], cwd = ".") =>
  io(() => run(name, args, { cwd }));
const medium = (file: string, heading: string, caption: string) =>
  `<figure><video controls playsinline preload="none" poster="${file}.jpg" src="${file}.mp4" aria-label="${heading}"></video><figcaption><strong>${heading}</strong> ${caption}</figcaption></figure>`;
function cast(r: Role) {
  return r.ids.join(" ");
}
function diagrams(d: Edition) {
  return (
    `<svg viewBox="0 0 540 240" role="img" aria-label="Proposed opening plan. Two coils of twenty dancers with A1 and E1 facing across the gap.">
 <defs><pattern id="grid" patternUnits="userSpaceOnUse" width="36" height="36"><path d="M15 18h6m-3 -3v6" stroke="#8eaba8" stroke-opacity=".48"/></pattern></defs>
 <rect width="540" height="240" fill="url(#grid)"/>` +
    [-1, 1]
      .map((side, k) => {
        const pts = d.coil.map(([x, y]) => [
          270 + side * (4.15 + x) * 33,
          102 + y * 33,
        ]);
        const path = pts
          .map(([x, y], i) => {
            if (!i) return "M" + x + " " + y;
            const [a, b] = pts[i - 1],
              [u, v] = pts[Math.max(0, i - 2)],
              [p, q] = pts[Math.min(19, i + 1)];
            return (
              "C" +
              [
                a + (x - u) / 6,
                b + (y - v) / 6,
                x - (p - a) / 6,
                y - (q - b) / 6,
                x,
                y,
              ].join(" ")
            );
          })
          .join("");
        return (
          `<path d="${path}" fill="none" stroke="#739194" stroke-width="1.7"/>` +
          pts
            .map(
              ([x, y], i) =>
                `<g transform="translate(${x} ${y})"><circle r="8" fill="${d.colors[k * 4 + Math.floor(i / 5)]}" stroke="#fff" stroke-width="2"/><title>${d.cast[k * 20 + i]}</title>${i === 0 || i === 19 ? `<text text-anchor="middle" y="-13" font-size="13" font-weight="650">${d.cast[k * 20 + i]}</text>` : ""}</g>`,
            )
            .join("")
        );
      })
      .join("") +
    "</svg>"
  );
}
function chapter(c: Cue, d: Edition) {
  const staff = new Map<string, Role[]>();
  for (const r of c.roles) {
    const k = r.box.join();
    staff.set(k, [...(staff.get(k) ?? []), r]);
  }
  const gestures = new Map<string, typeof c.blocks>();
  for (const b of c.blocks) {
    const k = crop(b);
    gestures.set(k, [...(gestures.get(k) ?? []), b]);
  }
  return `<details class="chapter" id="${c.key}"><summary><b>${c.key}</b><span>${c.title}</span><small>${bars(c.start, c.bars)}</small></summary>
 <div class="paper"><div class="timing"><button data-jump="${c.key}">▶ View in film</button>
 <span>Béla ${stamp(c.start ? d.stamps[c.start] : 0)}<br>Rehearsal ${stamp(c.start * 1.25)}</span><a href="#${c.key}">Link to ${c.key}</a></div>
 <div class="argument"><div><h4>Reading the evidence</h4><p>${notes[c.key]}</p><p class="question"><b>Open question</b> &nbsp;${c.doubt}</p></div>
 <figure>${windowImage(c.page, c.check, "uncertain detail")}<figcaption>Detail in question · ${c.key}</figcaption></figure></div>
 <h4>Who reads each staff?</h4><div class="staffs">${[...staff.values()].map((roles) => `<div class="staff">${windowImage(c.page, roles[0].box, "staff")}<div>${roles.map((r) => `<p><b>${r.mirror ? "Reflected" : "Direct"} · ${cast(r)}</b><br>${r.action}</p>`).join("")}</div></div>`).join("")}</div>
 <h4>Gesture evidence</h4><p>Choose an excerpt to locate it on the full sheet. Each bar link selects the first listed dancer in the reader. The inset in the film follows its own cast.</p>
 <div class="gestures">${[...gestures.values()]
   .map(
     (
       rows,
     ) => `<figure><button class="crop" data-rect="${rows[0].source_page},${rows[0].box}" aria-label="Enlarge gesture from sheet ${rows[0].source_page}"><img loading="lazy" src="${crop(rows[0])}" alt="Gesture from sheet ${rows[0].source_page}"></button>
 <figcaption>Sheet ${rows[0].source_page} · ${rows[0].box.join(", ")} px</figcaption>
 ${rows.map((b) => `<div class="entry"><button data-person="${b.ids[0]}" data-bar="${b.start}">${bars(b.start, b.length)} ↗</button><b>${cast(b)}</b><p>${b.action}</p><small>${b.mirror ? "Reflected" : "Direct"} · ${b.support}, ${b.level} · L ${b.arms[0]}° / R ${b.arms[1]}°</small></div>`).join("")}</figure>`,
   )
   .join("")}</div></div></details>`;
}
function page(d: Edition, reading: string, sources: string, floor: string) {
  const md = (text: string) =>
    String(marked.parse(text, { async: false }))
      .replace(/href="scans\/0(\d).jpg"/g, 'href="sheet$1.jpg"')
      .replace(
        /href="([a-z]+\.(?:py|json|md))"/g,
        `href="${repo}/blob/main/walzer/$1"`,
      )
      .replaceAll("<table>", '<div class="table" tabindex="0"><table>')
      .replaceAll("</table>", "</table></div>")
      .replaceAll("<h1>", "<h3>")
      .replaceAll("</h1>", "</h3>");
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
 <title>Titan Walzer · Dance studies</title><meta name="description" content="Antja Kennedy’s research project. Read Herbert Vogel’s score alongside forty dancers, nine photographs and two timings of Albrecht Knust’s Walzer.">
 <link rel="stylesheet" href="style.css"><link rel="icon" href="mark.svg"><script defer src="reader.js"></script></head>
 <body><a class="skip" href="#watch">Skip to film</a><header id="top"><div class="wrap"><a class="brand" href="#top"><img src="mark.svg" alt="" width="34">Dance studies</a>
 <nav><a href="#watch">Films</a><a href="#atlas">Score</a><a href="#method">Methods</a><a href="#related">Other studies</a><a href="#sources">Sources</a><a href="${repo}">GitHub ↗</a></nav></div></header>
 <main><div class="wrap intro"><div><a class="credit" href="#kennedy">A research project by Antja Kennedy</a>
 <h1>Titan Walzer</h1><p>How do forty dancers find their places in nine sheets of notation? A reconstruction of Albrecht Knust’s <em>Walzer</em> after motifs from Rudolf von Laban’s <em>Titan</em>, recorded in signs by Herbert Vogel.</p>
 <div class="links"><a class="primary" href="#watch">▶ &nbsp; Watch the films</a><a href="#atlas">Read the score</a></div></div>
 <figure>${diagrams(d)}<figcaption>Opening formation · Two coils of twenty, reconstructed from sheet 1</figcaption></figure></div>
 <section id="watch"><div class="wrap"><div class="watchhead"><h2>Film &amp; notation</h2><div class="modes" role="group" aria-label="Film and audio"><button data-mode="music" aria-pressed="true">Béla · Music</button><button data-mode="silent">Rehearsal · Silent</button><button data-mode="pulse">With click</button></div></div>
 <div class="desk"><div><video id="film" playsinline controls preload="metadata" aria-label="Walzer reconstruction with cue, dancer and source inset" poster="opening.jpg" src="titan-walzer-bela-7767.mp4"></video>
 <p hidden id="failure">Playback failed. <a href="#files">Open the film files directly.</a></p>
 <div class="pages" role="group" aria-label="Jump to sheet"><span>Sheet</span>${sheets.map((_, i) => `<button aria-label="Sheet ${i + 1}" data-page="${i + 1}">${i + 1}</button>`).join("")}</div>
 <div class="selectors"><label>Cue<select id="cue">${d.cues.map((c) => `<option value="${c.key}">${c.key} · ${c.title}</option>`).join("")}</select></label>
 <label>Dancer<select id="who"><option value="">Inset</option>${d.cast.map((n) => `<option>${n}</option>`).join("")}</select></label>
 <div><button id="prev" aria-label="Previous bar">−1 bar</button><button id="next" aria-label="Next bar">+1 bar</button></div></div>
 <div class="ticks"><span id="inset"></span><span id="now"></span></div></div>
 <aside id="live"></aside></div>
 <details class="help"><summary>How to compare the films</summary><p>Switch at any bar. The reader maps your position through the recording landmarks. The first 4.10 seconds of the Béla film precede the first mapped step. The rehearsal moves at 144 quarter notes per minute. Silent playback mutes its click track. You can also mute the recording in the video controls.</p>
 <p>The orange rectangle in the film marks the source. The pink line estimates progress upward and the amber crop isolates a doubt. Choose a dancer to change the accompanying notes. The inset stays as filmed. Arm targets are degrees from vertically down, before clearance adjustments. The modern sign illustrates one proposed support or hold.</p></details></div></section>
 <div class="wrap article"><section id="method" class="split"><div><h2>How we arrived at this reading</h2><p class="lead">The photographs constrain the cast more closely than they constrain the steps.</p></div>
 <div><h3>Evidence and inference</h3><p>We treated all nine photographs as the working score. The title identifies the third <em>Reigen</em> of <em>Titan</em> as the source of motifs. Penrose dates Knust’s arrangement to 1930–33. The photographed copy is undated. The date 1928 also belongs to the history of Kinetography, so it cannot date this copy by itself. <a href="#sources">See the source comparison.</a></p>
 <p>We first asked which people shared a staff. For each of 39 cues, the assignment test requires all forty identifiers exactly once. We then used the plans to constrain the routes between them. The program detected 84 of 86 reviewed regions on these same photographs. Human review supplied both missing branches in 5b and all symbolic interpretations.</p>
 <h3>Why 270 bars?</h3><p>The first count gave 180. Long slashes were the weak point. When the same music returned under them, we tried restoring longer passages. The alignment now indexes 270 rehearsal units. We can test that choice against the sound independently of the dancers.</p>
 <p>We aligned bass attacks and phrase boundaries on the untrimmed transfer. We then compared the spectral profiles of corresponding bars in a higher band against every circular shift. For the 32-unit return at 5c, mean cosine similarity was 0.669. The strongest shifted alternative scored 0.197. At 7d the sixteen-unit comparison gave 0.520 against 0.270. These comparisons support musical returns. They leave the exact gestures open.</p>
 <h3>Where the fit breaks</h3><p>At <a href="#7x">7x</a> we preserve twelve units over about ten audible bars. On the steady clock that takes 15 seconds. The record allows 7.60. Try counting the two versions, then leave out a pair while keeping the next downbeat fixed.</p>
 <button data-jump="7x">Compare 7x in the films</button></div></section>
 <section id="atlas"><h2>The annotated score</h2><p class="lead">Read upward from the foot of a staff. Open a cue to see its photographed evidence, the people assigned to it and the alternative reading.</p>
 <div class="index">${sheets.map((s, i) => `<a href="#sheet-${i + 1}"><img loading="lazy" src="sheet${i + 1}.jpg" alt=""><span>${pad(i + 1)}</span></a>`).join("")}</div>
 <div class="prose">${md(reading.split("## How to read the annotations")[1].split("## Rehearsal index")[0])}</div>
 ${sheets
   .map(([title, a, b], i) => {
     const n = i + 1,
       part = d.cues.filter((c) => c.page === n),
       start = part[0].start;
     return `<article id="sheet-${n}" class="split"><div class="plate"><a href="sheet${n}.jpg"><img loading="lazy" width="1500" height="2000" src="sheet${n}.jpg" alt="Vogel, sheet ${n}. Open full photograph."></a><div class="ticks"><a href="sheet${n}.jpg">Full sheet ↗</a><a href="#atlas">Index ↑</a></div></div>
 <div><div class="eyeline">Sheet ${pad(n)} &nbsp; / &nbsp; ${bars(
   start,
   part.reduce((s, c) => s + c.bars, 0),
 )}</div>
 <h3>${title}</h3><p>${a}</p><p>${b}</p>${
   n === 8
     ? md(
         reading
           .split("## Check the last regrouping")[1]
           .split("## Revising")[0]
           .split("Here is the full expansion")[1]
           .split("The fourth dancer")[0]
           .replace(/^ used for placement./, ""),
       )
     : ""
 }
 ${part.map((c) => chapter(c, d)).join("")}</div></article>`;
   })
   .join("")}</section>
 <section class="split" id="checks"><h2>Testing the reconstruction</h2><div>
 <p>All 1,560 cue assignments expand into 4,692 movement entries. The model fits curves to the written formations, then adjusts routes to manage spacing and speed. On sheet 3, for instance, the passing and yielding lateral amplitudes start at 1.38 and 0.67 model metres. The photograph supplies neither distance.</p>
 <p>Both films use the same routes. The musical version interpolates them at the transfer’s tempo and recalculates planted feet. A two-segment leg solution bends the knee. The clearance pass can change an arm elevation by up to 13°. Each algorithm adds information beyond the notation.</p>
 <table><thead><tr><th>Model check</th><th>Béla</th><th>Rehearsal</th></tr></thead><tbody><tr><td>Poses examined</td><td>208,040</td><td>324,000</td></tr><tr><td>Fastest centre</td><td>3.01 m/s</td><td>1.99 m/s</td></tr><tr><td>Closest centres</td><td>1.1985 m</td><td>1.1985 m</td></tr><tr><td>Close arm passes</td><td><a href="music-passes.csv">352 CSV</a></td><td><a href="rehearsal-passes.csv">423 CSV</a></td></tr></tbody></table>
 <p>The last row counts intervals where sampled limb centres came within 6 cm. Actual surfaces can intersect. Inspect 5a, 6c–d and 7d with dancers before deciding grips. Simulated forefoot drift below 0.000002 m per frame tests the numerical constraint only.</p>
 <p>${link("walzer", "Reconstruction code")} · ${link("walzer/checks", "Measurement records")} · ${link("site", "TypeScript and Effect 4 reader")}</p></div></section>
 <section id="related"><h2>Other movement studies</h2><p class="lead">Two separate experiments ask what a written sign can tell us about support and what a movement script can tell a body to do.</p>
 <h3>Eight beats on the floor</h3><div class="pair">${medium("labanotation-codex", "Codex · 11 seconds.", "Python inverse kinematics and a C++ rasterizer. " + link("floor/video-codex", "Source"))}${medium("labanotation-gemini", "Gemini · 11 seconds.", "Three.js with a frame-by-frame Chromium render. " + link("floor/video-gemini", "Source"))}</div>
 <div class="prose"><p>Three readings agreed on two four-beat measures. Opus questioned the torso-support boxes. Gemini initially kept the body on the floor. The Codex reading explained the plus signs as sitting-bone support. The posterior torso sign returns only at the end. That sequence favours a rise to sitting followed by a four-count roll down.</p>
 <p>Both renderers received that same interpretation. Compare the left palm and rising hip at 4.10 seconds, the sitting position at 5.38 and the arm paths at 7.25. Agreement here tests implementation. The span of the opening torso action, the precise knee extension and the note value under the meter remain open. The Walzer renderer adapts the first study’s body meshes and rasterizer.</p>
 <details><summary>Read the floor score beat by beat</summary><a href="floor.jpg"><img class="floor" loading="lazy" alt="Separate floor exercise, measures 7 and 8" src="floor.jpg"></a>${md(floor.slice(floor.indexOf("## Exact Score")).replaceAll("score.jpg", "floor.jpg"))}</details></div>
 <h3>From a solo script to an ensemble</h3><div class="pair">${medium("laban-solo", "First solo.", "A small direction vocabulary on an articulated figure. " + link("solo", "Solo code"))}${medium("duet", "Call and response.", "Mei opens and Kai answers one beat later. " + link("visualiser", "Ensemble code"))}</div>
 <div class="prose"><p>The original <a href="https://github.com/CirilBohak/LabanVisualiser">LabanVisualiser</a> LINTEL routines translate direction and level into rotations. The first implementation tests whether changing one arm leaves the other still. The ensemble version maps each gesture to a clothed MakeHuman model with 55 joints. At nine seconds, compare Mei’s supporting foot and Kai’s descending leg.</p>
 <p>The solver uses each rig’s bone lengths and ankle targets. It supports delays, facings and separate scripts in one frame. It accepts a limited set of LED records and gestures in place. Walking, turning, contact and full scanned scores remain outside its scope. The Walzer therefore has a separate route and contact planner.</p>
 <p><a href="solo.html">Open solo</a> · <a href="player.html">Open duet</a> · <a href="trio.html">Open trio</a> · ${link("visualiser/examples", "Editable scores")} · ${link("visualiser/models", "Model credits")}</p></div></section>
 <section id="files" class="split"><h2>Study materials</h2><div class="downloads">
 <a href="Walzer-Bela.html">Interactive dancer reader <small>Offline HTML · 7.8 MB</small></a>
 <a href="Walzer-parts.zip">Forty booklets, excerpts and data <small>ZIP · 23 MB</small></a>
 <a href="titan-walzer-bela-7767.mp4">Béla recording alignment <small>3:37 · 189 MB</small></a>
 <a href="titan-walzer-rehearsal.mp4">Labelled rehearsal with click <small>5:38 · 283 MB</small></a>
 <a href="dance-studies.mp4">How to examine a cue <small>14 seconds</small></a>
 <a href="walzer-guide.mp4">Offline reader demonstration <small>20 seconds</small></a>
 <a href="SHA256SUMS">File checksums <small>SHA-256</small></a>
 <a href="${repo}">All source code <small>GitHub ↗</small></a></div></section>
 <section id="sources"><h2>Sources &amp; critical apparatus</h2>
 <div class="prose">${md(
   sources
     .split("## Finding the music")[0]
     .replace(/^# .*\n/, "")
     .replace("## Which work is this?", "### Attribution and dating"),
 )}
 <h3>Identifying the recording</h3>${md(sources.split("## Finding the music")[1].split("### An independent check")[0])}
 <details><summary>Reproduce the musical comparison</summary>${md(sources.split("### An independent check of the musical returns")[1])}</details>
 <details><summary>Rehearsal concordance and correction procedure</summary>${md(reading.split("## Rehearsal index")[1].split("## Check the last regrouping")[0] + reading.split("## Revising a reading")[1])}</details></div></section>
 </div></main>
 <footer id="kennedy"><div class="wrap split"><div><h2>Antja Kennedy</h2><p>Project lead · Berlin, Germany</p></div><div>
 <blockquote lang="de">„Die LBBS helfen mir auch, schnell zu erfassen, was eine Gruppe/ein Individuum braucht um den nächsten Schritt in seinem/ihrem Prozess zu gehen.“</blockquote>
 <p>Antja Kennedy, <a href="https://www.antjakennedy.de/unterricht/" lang="de">Unterricht</a>. In her account of teaching, Kennedy describes how Laban/Bartenieff Movement Studies help her recognise what a group or individual needs to take the next step.</p>
 <p>That change of scale informs this study. Compare an individual’s reach with the route of a whole file. Kennedy’s <a href="https://www.antjakennedy.de/vortr%C3%A4ge/">Berlin lectures on movement choirs and notation</a> and her work as a <a href="https://www.laban-eurolab.org/english/about-us/antja-kennedy/">co-founder of Tanzfabrik Berlin</a> give context for the project.</p>
 <p>Prepared for Kennedy’s review. The computational readings and unresolved choices are the editors’ proposals. Her quotation concerns teaching.</p>
 <a href="#top">Back to the opening ↑</a></div></div></footer>
 <dialog id="plate" aria-labelledby="coords"><div class="ticks"><b id="coords"></b><button id="zoom">Actual size</button><a id="original">Open image</a><button id="close">Close ×</button></div><div id="pane"><div id="full"></div></div></dialog>
 <script type="application/json" id="score">${JSON.stringify(d).replaceAll("<", "\\u003c")}</script>
 </body></html>`;
}
const program = Effect.gen(function* () {
  yield* io(() => rm(dest, { force: true, recursive: true }));
  yield* io(() => mkdir(dest));
  const python = process.env.PYTHON || ".venv/bin/python";
  yield* command(python, ["../site/export.py"], "../walzer");
  const d: Edition = JSON.parse(yield* load(dest + "edition.json"));
  if (d.cues.some((c) => !notes[c.key]))
    return yield* Effect.fail(new Error("Missing interpretation"));
  const media = Object.keys(JSON.parse(yield* load("media.json")));
  yield* Effect.forEach(media, (f) => copy("media/" + f, f), {
    concurrency: 3,
  });
  yield* Effect.forEach(["source-serif-4", "dm-sans"], (font) =>
    Effect.all([
      copy(
        "node_modules/@fontsource-variable/" +
          font +
          "/files/" +
          font +
          "-latin-wght-normal.woff2",
        font + ".woff2",
      ),
      copy(
        "node_modules/@fontsource-variable/" + font + "/LICENSE",
        font + "-license.txt",
      ),
    ]),
  );
  yield* copy("../floor/score.jpg", "floor.jpg");
  yield* copy("style.css", "style.css");
  yield* copy("mark.svg", "mark.svg");
  yield* Effect.forEach(
    [
      "titan-walzer-bela-7767",
      "labanotation-codex",
      "labanotation-gemini",
      "laban-solo",
      "duet",
    ],
    (name, i) =>
      command("ffmpeg", [
        "-v",
        "error",
        "-ss",
        i ? "4.1" : "0",
        "-i",
        "media/" + name + ".mp4",
        "-frames:v",
        "1",
        "-q:v",
        "2",
        dest + (i ? name : "opening") + ".jpg",
      ]),
    { concurrency: 2 },
  );
  const [reading, sources, floor] = yield* Effect.all([
    load("../walzer/reading.md"),
    load("../walzer/sources.md"),
    load("../floor/reading.md"),
  ]);
  yield* io(() =>
    writeFile(dest + "index.html", page(d, reading, sources, floor)),
  );
  yield* io(() =>
    build({
      entryPoints: ["reader.ts"],
      bundle: true,
      minify: true,
      outfile: dest + "reader.js",
      target: "es2023",
    }),
  );
  console.log("Built all nine sheets and 39 cue readings.");
});
await Effect.runPromise(program);
