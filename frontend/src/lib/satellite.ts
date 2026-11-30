// Real satellite imagery for the hero, the creme cards and the atlas.
// Default: Sentinel-2 cloudless 2023 by EOX (10 m, cloud-free mosaic), licensed CC BY-NC-SA 4.0,
// which suits a non-commercial student project. Override with VITE_SATELLITE_TILES and
// VITE_SATELLITE_ATTRIBUTION; check the licence of whatever you switch to.

export const TILE_URL = (import.meta.env.VITE_SATELLITE_TILES as string | undefined)
  || "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2023_3857/default/g/{z}/{y}/{x}.jpg";
export const TILE_ATTRIBUTION = (import.meta.env.VITE_SATELLITE_ATTRIBUTION as string | undefined)
  || "Sentinel-2 cloudless 2023 by EOX IT Services GmbH (contains modified Copernicus Sentinel data 2023), CC BY-NC-SA 4.0";
export const TILE_MAX_ZOOM = 16;
const TS = 256;

export type LonLat = [number, number];

/** Web Mercator world pixel coordinates at zoom z. */
export function world(lon: number, lat: number, z: number): [number, number] {
  const s = TS * 2 ** z;
  const r = (Math.max(-85, Math.min(85, lat)) * Math.PI) / 180;
  return [((lon + 180) / 360) * s, ((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * s];
}

export interface View { cx: number; cy: number; z: number; w: number; h: number; }

export function viewFor(center: LonLat, z: number, w: number, h: number): View {
  const [cx, cy] = world(center[0], center[1], z);
  return { cx, cy, z, w, h };
}

/** Zoom that fits a lon/lat box into w x h (css px) with padding (fraction of the frame). */
export function fitZoom(b: { west: number; south: number; east: number; north: number }, w: number, h: number, pad = 0.1) {
  const [x0, y0] = world(b.west, b.north, 0), [x1, y1] = world(b.east, b.south, 0);
  const zx = Math.log2((w * (1 - 2 * pad)) / Math.max(1e-9, x1 - x0));
  const zy = Math.log2((h * (1 - 2 * pad)) / Math.max(1e-9, y1 - y0));
  return Math.min(zx, zy, TILE_MAX_ZOOM + 1);
}

/** lon/lat -> css px inside the view. */
export function project(v: View, lon: number, lat: number): [number, number] {
  const [x, y] = world(lon, lat, v.z);
  return [x - v.cx + v.w / 2, y - v.cy + v.h / 2];
}

/** css px inside the view -> lon/lat. */
export function unproject(v: View, x: number, y: number): [number, number] {
  const s = TS * 2 ** v.z;
  const wx = x + v.cx - v.w / 2, wy = y + v.cy - v.h / 2;
  const lon = (wx / s) * 360 - 180;
  const lat = (Math.atan(Math.sinh(Math.PI * (1 - (2 * wy) / s))) * 180) / Math.PI;
  return [lon, lat];
}

/**
 * Draw a north-up raster that spans `b` (lon/lat, linear in latitude like the JRC layers) into the
 * view, cropping the source to what is visible so zoomed-in views stay crisp and cheap.
 */
export function drawRasterInView(g: CanvasRenderingContext2D, img: CanvasImageSource & { width: number; height: number }, b: { west: number; south: number; east: number; north: number }, v: View, dpr: number) {
  const W = img.width, H = img.height;
  const [lw, ln] = unproject(v, 0, 0), [le, ls] = unproject(v, v.w, v.h);
  const col = (lon: number) => ((lon - b.west) / (b.east - b.west)) * W;
  const row = (lat: number) => ((b.north - lat) / (b.north - b.south)) * H;
  const c0 = Math.max(0, Math.floor(col(lw))), c1 = Math.min(W, Math.ceil(col(le)));
  const r0 = Math.max(0, Math.floor(row(ln))), r1 = Math.min(H, Math.ceil(row(ls)));
  if (c1 <= c0 || r1 <= r0) return;
  const lonAt = (c: number) => b.west + (c / W) * (b.east - b.west);
  const latAt = (r: number) => b.north - (r / H) * (b.north - b.south);
  const [x0, y0] = project(v, lonAt(c0), latAt(r0)), [x1, y1] = project(v, lonAt(c1), latAt(r1));
  g.drawImage(img, c0, r0, c1 - c0, r1 - r0, x0 * dpr, y0 * dpr, (x1 - x0) * dpr, (y1 - y0) * dpr);
}

const tiles = new Map<string, Promise<HTMLImageElement | null>>();
function tile(z: number, x: number, y: number) {
  const n = 2 ** z;
  const xx = ((x % n) + n) % n;
  const key = `${z}/${xx}/${y}`;
  if (!tiles.has(key)) {
    tiles.set(key, new Promise((resolve) => {
      const img = new Image();
      img.decoding = "async";
      img.onload = () => resolve(img);
      img.onerror = () => resolve(null);
      img.src = TILE_URL.replace("{z}", String(z)).replace("{x}", String(xx)).replace("{y}", String(y));
    }));
  }
  return tiles.get(key)!;
}

/** Draw the satellite mosaic for a view into a canvas (sized w*dpr x h*dpr). Resolves when all tiles are drawn. */
export async function drawSatellite(canvas: HTMLCanvasElement, v: View, dpr: number, isCurrent: () => boolean = () => true) {
  const ctx = canvas.getContext("2d")!;
  const tz = Math.max(0, Math.min(TILE_MAX_ZOOM, Math.ceil(v.z + Math.log2(dpr) - 0.25)));
  const k = 2 ** (v.z - tz); // css px per tile px
  const [cxT, cyT] = [v.cx / 2 ** (v.z - tz), v.cy / 2 ** (v.z - tz)];
  const left = cxT - v.w / 2 / k, top = cyT - v.h / 2 / k;
  const x0 = Math.floor(left / TS), y0 = Math.floor(top / TS);
  const x1 = Math.floor((left + v.w / k) / TS), y1 = Math.floor((top + v.h / k) / TS);
  const n = 2 ** tz;
  const jobs: Promise<void>[] = [];
  for (let ty = Math.max(0, y0); ty <= Math.min(n - 1, y1); ty++) {
    for (let tx = x0; tx <= x1; tx++) {
      jobs.push(tile(tz, tx, ty).then((img) => {
        if (!img || !isCurrent()) return;
        const dx = (tx * TS - left) * k * dpr, dy = (ty * TS - top) * k * dpr, s = TS * k * dpr;
        ctx.drawImage(img, Math.floor(dx), Math.floor(dy), Math.ceil(s) + 1, Math.ceil(s) + 1);
      }));
    }
  }
  await Promise.all(jobs);
}

/** MapLibre raster source for the same imagery (used by the atlas). */
export const satelliteSource = () => ({
  type: "raster" as const,
  tiles: [TILE_URL],
  tileSize: 256,
  maxzoom: TILE_MAX_ZOOM,
  attribution: TILE_ATTRIBUTION,
});
