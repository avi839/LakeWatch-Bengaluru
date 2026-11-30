import type { LakeFeature, LayersInfo, Ring } from "./api";

export type Bounds = LayersInfo["bounds"];

/** Equirectangular projection of lon/lat into a w x h box covering `b` (good enough at city scale). */
export function projector(b: Bounds, w: number, h: number) {
  const kx = w / (b.east - b.west);
  const ky = h / (b.north - b.south);
  return (lon: number, lat: number): [number, number] => [(lon - b.west) * kx, (b.north - lat) * ky];
}

/** Where a `srcW x srcH` image lands when drawn with object-fit: cover into `w x h`. */
export function coverRect(srcW: number, srcH: number, w: number, h: number) {
  const s = Math.max(w / srcW, h / srcH);
  const dw = srcW * s, dh = srcH * s;
  return { x: (w - dw) / 2, y: (h - dh) / 2, w: dw, h: dh };
}

/** Projection that fits all features into w x h, keeping shapes true (cos-latitude corrected). */
export function fitProjector(features: LakeFeature[], w: number, h: number, pad = 0.08) {
  let W = Infinity, S = Infinity, E = -Infinity, N = -Infinity;
  for (const f of features) { const [[a, b], [c, d]] = featureBounds(f); W = Math.min(W, a); S = Math.min(S, b); E = Math.max(E, c); N = Math.max(N, d); }
  if (!Number.isFinite(W)) return (_lon: number, _lat: number): [number, number] => [0, 0];
  const k = Math.cos((((S + N) / 2) * Math.PI) / 180);
  const gw = (E - W) * k || 1e-6, gh = N - S || 1e-6;
  const s = Math.min((w * (1 - 2 * pad)) / gw, (h * (1 - 2 * pad)) / gh);
  const ox = (w - gw * s) / 2, oy = (h - gh * s) / 2;
  return (lon: number, lat: number): [number, number] => [ox + (lon - W) * k * s, oy + (N - lat) * s];
}

function rings(f: LakeFeature): Ring[] {
  return f.geometry.type === "Polygon" ? f.geometry.coordinates : f.geometry.coordinates.flat();
}

/** SVG path data for a lake outline, in the projected space. */
export function lakePath(f: LakeFeature, project: (lon: number, lat: number) => [number, number]) {
  return rings(f)
    .map((r) => r.map(([x, y], i) => { const [px, py] = project(x, y); return `${i ? "L" : "M"}${px.toFixed(1)} ${py.toFixed(1)}`; }).join("") + "Z")
    .join("");
}

export function featureBounds(f: LakeFeature): [[number, number], [number, number]] {
  let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
  for (const r of rings(f)) for (const [x, y] of r) { w = Math.min(w, x); e = Math.max(e, x); s = Math.min(s, y); n = Math.max(n, y); }
  return [[w, s], [e, n]];
}
