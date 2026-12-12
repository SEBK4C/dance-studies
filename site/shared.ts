export type Role = {
  ids: string[];
  box: number[];
  action: string;
  arms: number[];
  support: string;
  level: string;
  motif: string;
  mirror: boolean;
};
export type Block = Role & {
  sign: string;
  start: number;
  length: number;
  source_page: number;
};
export type Cue = {
  title: string;
  key: string;
  page: number;
  start: number;
  bars: number;
  roles: Role[];
  blocks: Block[];
  check: number[];
  focus: string;
  doubt: string;
};
export type Edition = {
  cast: string[];
  colors: string[];
  coil: number[][];
  stamps: number[];
  spare: string;
  cues: Cue[];
};
export const pad = (n: number) => String(n).padStart(2, "0");
export const stamp = (t: number) =>
  Math.floor(t / 60) + ":" + (t % 60).toFixed(2).padStart(5, "0");
export const bars = (s: number, n: number) =>
  n === 1 ? "Bar " + (s + 1) : "Bars " + (s + 1) + "–" + (s + n);
export const crop = (b: Block) =>
  "crops/" + pad(b.source_page) + "/" + b.box.join("-") + ".png";
export function seconds(t: number, record: boolean, grid: number[]) {
  if (!record) return t * 1.25;
  const b = Math.min(269, Math.floor(t));
  return grid[b] + (t - b) * (grid[b + 1] - grid[b]);
}
export function position(s: number, record: boolean, grid: number[]) {
  if (!record) return Math.min(s / 1.25, 269.99999);
  if (s <= grid[0]) return 0;
  const i = grid.findIndex((v) => v > s);
  return i < 0
    ? 269.99999
    : i - 1 + (s - grid[i - 1]) / (grid[i] - grid[i - 1]);
}
export function windowImage(page: number, box: number[], label: string) {
  const [x, y, r, d] = box;
  return `<button class="crop" data-rect="${page},${box}" aria-label="Enlarge ${label} on sheet ${page}"><svg viewBox="${x} ${y} ${r - x} ${d - y}" aria-hidden="true"><image href="sheet${page}.jpg" width="1500" height="2000"/></svg></button>`;
}
