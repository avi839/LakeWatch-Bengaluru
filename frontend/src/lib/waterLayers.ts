// Loads the yearly water overlays (/layers/{year}.png) and recolours them into the house
// palette. The API paints seasonal water light blue (123,179,226) and permanent water dark
// blue (11,70,150); we map those two classes to our own colours, once per year, and cache.
import { api, layerUrl, type CityYear, type LayersInfo } from "./api";

export type RGBA = [number, number, number, number];
export interface Palette { seasonal: RGBA; permanent: RGBA; }

export const PALETTES = {
  water: { seasonal: [244, 243, 232, 120], permanent: [244, 243, 232, 255] } as Palette,
  loss: { seasonal: [241, 102, 77, 150], permanent: [241, 102, 77, 230] } as Palette,
  yellow: { seasonal: [235, 252, 114, 120], permanent: [235, 252, 114, 255] } as Palette,
};

const raw = new Map<number, Promise<HTMLImageElement>>();
const tinted = new Map<string, Promise<HTMLCanvasElement>>();

function loadImage(year: number): Promise<HTMLImageElement> {
  if (!raw.has(year)) {
    raw.set(year, new Promise((resolve, reject) => {
      const img = new Image();
      img.decoding = "async";
      // the deployed API is on another origin: request with CORS so the pixels stay readable (getImageData)
      img.crossOrigin = "anonymous";
      img.onload = () => resolve(img);
      img.onerror = () => { raw.delete(year); reject(new Error(`no layer for ${year}`)); };
      img.src = layerUrl(year);
    }));
  }
  return raw.get(year)!;
}

function recolour(img: HTMLImageElement, pal: Palette): HTMLCanvasElement {
  const c = document.createElement("canvas");
  c.width = img.naturalWidth;
  c.height = img.naturalHeight;
  const ctx = c.getContext("2d", { willReadFrequently: true })!;
  ctx.drawImage(img, 0, 0);
  const im = ctx.getImageData(0, 0, c.width, c.height);
  const d = im.data;
  for (let i = 0; i < d.length; i += 4) {
    if (d[i + 3] === 0) continue;
    const p = d[i] < 70 ? pal.permanent : pal.seasonal; // permanent has a low red channel
    d[i] = p[0]; d[i + 1] = p[1]; d[i + 2] = p[2]; d[i + 3] = p[3];
  }
  ctx.putImageData(im, 0, 0);
  return c;
}

export function layer(year: number, palette: keyof typeof PALETTES = "water"): Promise<HTMLCanvasElement> {
  const key = `${palette}:${year}`;
  if (!tinted.has(key)) {
    const p = loadImage(year).then((img) => recolour(img, PALETTES[palette]));
    p.catch(() => tinted.delete(key));
    tinted.set(key, p);
  }
  return tinted.get(key)!;
}

export interface LayerContext { info: LayersInfo; years: number[]; city: Map<number, CityYear>; }

/** Years that actually hold data (the API lists 1984-2021, but 1984-87 are empty over Bengaluru). */
export async function layerContext(): Promise<LayerContext> {
  const [info, city] = await Promise.all([api.layersInfo(), api.city().catch(() => [] as CityYear[])]);
  const byYear = new Map(city.map((c) => [c.year, c]));
  const years = info.years.filter((y) => {
    const c = byYear.get(y);
    return !c || (c.nodata < c.n && c.tot_km2 > 0);
  });
  return { info, years: years.length ? years : info.years, city: byYear };
}

/** Preload a set of years, reporting progress 0..1. Missing years are skipped. */
export async function preload(years: number[], palette: keyof typeof PALETTES, onProgress?: (p: number) => void) {
  let done = 0;
  await Promise.all(years.map((y) => layer(y, palette).catch(() => null).finally(() => onProgress?.(++done / years.length))));
}

/** "1988-1997 vs 2012-2021" -> [[1988, 1997], [2012, 2021]] (falls back to the poster windows). */
export function parseWindow(label: string | undefined): [[number, number], [number, number]] {
  const m = label?.match(/(\d{4})-(\d{4}).*?(\d{4})-(\d{4})/);
  return m ? [[+m[1], +m[2]], [+m[3], +m[4]]] : [[1988, 1997], [2012, 2021]];
}

export interface ChangeLayers { lost: HTMLCanvasElement; gained: HTMLCanvasElement; kept: HTMLCanvasElement; all: HTMLCanvasElement; }

/** Per-pixel count of years with water (seasonal or permanent) among `years`. */
async function waterCounts(years: number[]) {
  let acc: Uint8Array | null = null, w = 0, h = 0, n = 0;
  const c = document.createElement("canvas");
  const g = c.getContext("2d", { willReadFrequently: true })!;
  for (const y of years) {
    const img = await loadImage(y).catch(() => null);
    if (!img) continue;
    if (!acc) { w = img.naturalWidth; h = img.naturalHeight; c.width = w; c.height = h; acc = new Uint8Array(w * h); }
    g.clearRect(0, 0, w, h);
    g.drawImage(img, 0, 0);
    const d = g.getImageData(0, 0, w, h).data;
    for (let i = 0, p = 3; i < acc.length; i++, p += 4) if (d[p]) acc[i]++;
    n++;
  }
  return { acc, w, h, n };
}

const changeCache = new Map<string, Promise<ChangeLayers | null>>();

/**
 * Where water was lost, gained or kept between two windows of years, pixel by pixel:
 * lost = water in at least half of the early years and under a quarter of the late years,
 * gained = the reverse, kept = water in at least half of both. Everything else stays clear.
 */
export function changeLayers(available: number[], early: [number, number], late: [number, number]): Promise<ChangeLayers | null> {
  const key = `${early}|${late}|${available.length}`;
  if (!changeCache.has(key)) {
    changeCache.set(key, (async () => {
      const pick = ([a, b]: [number, number]) => available.filter((y) => y >= a && y <= b);
      const E = await waterCounts(pick(early)), L = await waterCounts(pick(late));
      if (!E.acc || !L.acc || !E.n || !L.n) return null;
      const { w, h } = E;
      const make = () => { const c = document.createElement("canvas"); c.width = w; c.height = h; const g = c.getContext("2d")!; return { c, g, im: g.createImageData(w, h) }; };
      const out = { lost: make(), gained: make(), kept: make(), all: make() };
      const put = (t: ReturnType<typeof make>, p: number, rgba: RGBA) => { const d = t.im.data; d[p] = rgba[0]; d[p + 1] = rgba[1]; d[p + 2] = rgba[2]; d[p + 3] = rgba[3]; };
      const RED: RGBA = [241, 102, 77, 235], GREEN: RGBA = [0, 211, 153, 225], CREME: RGBA = [244, 243, 232, 150];
      for (let i = 0; i < E.acc.length; i++) {
        const e = E.acc[i] / E.n, l = L.acc[i] / L.n, p = i * 4;
        if (e >= 0.5 && l < 0.25) { put(out.lost, p, RED); put(out.all, p, RED); }
        else if (l >= 0.5 && e < 0.25) { put(out.gained, p, GREEN); put(out.all, p, GREEN); }
        else if (e >= 0.5 && l >= 0.5) { put(out.kept, p, CREME); put(out.all, p, CREME); }
      }
      for (const t of Object.values(out)) t.g.putImageData(t.im, 0, 0);
      return { lost: out.lost.c, gained: out.gained.c, kept: out.kept.c, all: out.all.c };
    })().catch(() => null));
  }
  return changeCache.get(key)!;
}
