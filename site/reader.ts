import { Effect } from "effect";
import {
  position,
  seconds,
  crop,
  bars,
  stamp,
  type Edition,
} from "./shared.ts";
const data: Edition = JSON.parse(
  document.getElementById("score")!.textContent!,
);
const { cues, stamps } = data;
const el = <T extends HTMLElement = HTMLElement>(id: string) =>
  document.getElementById(id) as T;
const film = el<HTMLVideoElement>("film"),
  who = el<HTMLSelectElement>("who"),
  cue = el<HTMLSelectElement>("cue");
let music = true,
  last = "",
  pending: number | null = null;
const time = () => position(pending ?? film.currentTime, music, stamps);
function reflect() {
  const t = time(),
    bar = Math.floor(t),
    c = cues.findLast((c) => c.start <= bar)!;
  // The spare performer enters the inset 60% through chapter one in film frames.
  const featured =
    c.key === "1a" &&
    (pending ?? film.currentTime) >=
      (music ? Math.ceil(Math.ceil(stamps[10] * 24) * 0.6) / 24 : 7.5)
      ? data.spare
      : c.focus;
  const id = who.value || featured;
  const key = bar + id + featured;
  if (key === last) return;
  last = key;
  const b = c.blocks.find(
    (b) => b.ids.includes(id) && bar >= b.start && bar < b.start + b.length,
  )!;
  cue.value = c.key;
  el("live").innerHTML =
    `<div class="eyeline">Sheet ${c.page} &nbsp; / &nbsp; ${c.key} &nbsp; · &nbsp; Bar ${bar + 1} of 270</div>
 <h3>${c.title}</h3>
 <div class="action"><button class="crop" data-rect="${b.source_page},${b.box}" aria-label="Locate ${id} on sheet ${b.source_page}"><img src="${crop(b)}" alt="Staff excerpt"></button><div><strong>${id} · ${b.mirror ? "Reflected" : "Direct"} part</strong><p>${b.action}</p><small>Gesture from sheet ${b.source_page} · ${bars(b.start, b.length).toLowerCase()}</small></div></div>
 <div class="sign"><img src="${b.sign}" alt="Proposed modern sign"><span>${b.support} · ${b.level}<br><small>Arm targets L ${b.arms[0]}° / R ${b.arms[1]}°</small></span></div>
 <div class="question"><b>Open question</b><br>${c.doubt}</div>
 <a href="#${c.key}">Examine cue ${c.key}</a>`;
  el("inset").textContent = "Film inset " + featured;
  el("now").textContent =
    "Béla " + stamp(stamps[bar]) + "  /  Rehearsal " + stamp(bar * 1.25);
  for (const button of document.querySelectorAll<HTMLElement>("[data-page]"))
    button.setAttribute(
      "aria-pressed",
      String(Number(button.dataset.page) === c.page),
    );
  el<HTMLButtonElement>("prev").disabled = bar === 0;
  el<HTMLButtonElement>("next").disabled = bar === 269;
}
function seek(s: number) {
  pending = s;
  last = "";
  reflect();
  if (film.readyState > 0) {
    film.currentTime = s;
    pending = null;
  }
}
film.onloadedmetadata = () => {
  if (pending !== null) seek(pending);
};
film.onseeked = reflect;
film.ontimeupdate = reflect;
film.onplay = () => {
  el("failure").hidden = true;
};
film.onerror = () => {
  el("failure").hidden = false;
};
function tick() {
  reflect();
  if (!film.paused) film.requestVideoFrameCallback(tick);
}
if ("requestVideoFrameCallback" in film)
  film.onplaying = () => film.requestVideoFrameCallback(tick);
const resume = () =>
  Effect.runPromise(
    Effect.tryPromise(() => film.play()).pipe(
      Effect.catch(() =>
        Effect.sync(() => {
          if (film.error) el("failure").hidden = false;
        }),
      ),
    ),
  );
function mode(value: string) {
  const pos = time(),
    playing = !film.paused,
    change = music !== (value === "music");
  music = value === "music";
  if (change) {
    film.pause();
    film.removeAttribute("poster");
    film.src = music
      ? "titan-walzer-bela-7767.mp4"
      : "titan-walzer-rehearsal.mp4";
    film.load();
    seek(pos === 0 ? 0 : seconds(pos, music, stamps));
  }
  film.muted = value === "silent";
  if (!film.muted && !film.volume) film.volume = 1;
  if (change && playing) void resume();
  buttons();
}
function buttons() {
  const active = music
    ? "music"
    : film.muted || !film.volume
      ? "silent"
      : "pulse";
  document
    .querySelectorAll<HTMLElement>("[data-mode]")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.mode === active)),
    );
}
film.onvolumechange = buttons;
function go(bar: number) {
  const s = bar === 0 ? 0 : seconds(bar, music, stamps);
  seek(Math.ceil(s * 24 - 1e-6) / 24);
}
who.onchange = reflect;
cue.onchange = () => go(cues.find((c) => c.key === cue.value)!.start);
for (const name of ["prev", "next"])
  el(name).onclick = () =>
    go(
      Math.min(
        269,
        Math.max(0, Math.floor(time()) + (name === "prev" ? -1 : 1)),
      ),
    );
const dialog = el<HTMLDialogElement>("plate");
function locate(rect: string) {
  film.pause();
  const [page, x, y, r, b] = rect.split(",").map(Number);
  const full = el("full");
  full.innerHTML = `<img alt="Upright score sheet ${page}" src="sheet${page}.jpg"><i style="left:${x / 15}%;top:${y / 20}%;width:${(r - x) / 15}%;height:${(b - y) / 20}%"></i>`;
  el("coords").textContent =
    "Sheet " + page + " · " + [x, y, r, b].join(", ") + " px";
  el<HTMLAnchorElement>("original").href = "sheet" + page + ".jpg";
  dialog.showModal();
  function zoom(detail: boolean) {
    full.classList.toggle("detail", detail);
    el("zoom").textContent = detail ? "Fit sheet" : "Actual size";
    const pane = el("pane");
    pane.scrollLeft =
      ((x + r) / 3000) * full.offsetWidth - pane.clientWidth / 2;
    pane.scrollTop =
      ((y + b) / 4000) * full.offsetHeight - pane.clientHeight / 2;
  }
  zoom(false);
  el("zoom").onclick = () => zoom(!full.classList.contains("detail"));
}
el("close").onclick = () => dialog.close();
document.addEventListener("click", (e) => {
  const target = (e.target as Element).closest<HTMLElement>("button,a");
  if (!target) return;
  const { rect, mode: choice, page, jump, bar, person } = target.dataset;
  if (rect) locate(rect);
  if (choice) mode(choice);
  if (page) go(cues.find((c) => c.page === +page)!.start);
  if (jump || bar) {
    film.pause();
    if (person) who.value = person;
    go(bar ? +bar : cues.find((c) => c.key === jump)!.start);
    el("watch").scrollIntoView();
    cue.focus({ preventScroll: true });
  }
  if (target.getAttribute("href") === location.hash) openHash();
  if (target.matches('a[href^="#"]') && !target.matches('[href="#watch"]'))
    film.pause();
});
function openHash() {
  const key = location.hash.slice(1);
  const section = document.getElementById(key);
  if (section instanceof HTMLDetailsElement) {
    section.open = true;
    section.scrollIntoView();
  }
}
window.addEventListener("hashchange", openHash);
openHash();
buttons();
reflect();
