// Isometric line-art scene for the "Why lakes shrink" section: a lake on a ground plate, the old
// shoreline, buildings on the former lake bed, a feeder channel cut by a road, a sewage outfall
// and a rain gauge. Everything is generated as SVG path data in a 1200 x 880 viewBox.

const U = 26, OX = 600, OY = 210;
const C = Math.cos(Math.PI / 6);

export type Pt = [number, number];
export const VIEW = { w: 1200, h: 880 };

/** plan (x, y) + height z -> screen. */
export function P(x: number, y: number, z = 0): Pt {
  return [OX + (x - y) * C * U, OY + (x + y) * 0.5 * U - z * U];
}

const f = (n: number) => n.toFixed(1);
const M = ([x, y]: Pt) => `M${f(x)} ${f(y)}`;
const L = ([x, y]: Pt) => `L${f(x)} ${f(y)}`;

export function poly(pts: [number, number, number?][], close = true) {
  return pts.map((p, i) => (i ? L : M)(P(p[0], p[1], p[2] ?? 0))).join("") + (close ? "Z" : "");
}

/** Closed organic outline around (cx, cy) in plan, radius r(theta). */
function blob(cx: number, cy: number, r: (t: number) => number, z = 0, n = 96) {
  const pts: [number, number, number][] = [];
  for (let i = 0; i < n; i++) { const t = (i / n) * Math.PI * 2; pts.push([cx + Math.cos(t) * r(t), cy + Math.sin(t) * r(t), z]); }
  return poly(pts);
}

/** Visible faces of an extruded box (top, front-left, front-right) plus floor lines. */
function box(x: number, y: number, w: number, d: number, h: number, floors = 0.62) {
  const top = poly([[x, y, h], [x + w, y, h], [x + w, y + d, h], [x, y + d, h]]);
  const right = poly([[x + w, y, 0], [x + w, y + d, 0], [x + w, y + d, h], [x + w, y, h]]);
  const left = poly([[x, y + d, 0], [x + w, y + d, 0], [x + w, y + d, h], [x, y + d, h]]);
  let lines = "";
  for (let z = floors; z < h - 0.2; z += floors) {
    lines += poly([[x + w, y + 0.18, z], [x + w, y + d - 0.18, z]], false);
    lines += poly([[x + 0.18, y + d, z], [x + w - 0.18, y + d, z]], false);
  }
  return { faces: [top, left, right], lines, depth: x + y + w + d };
}

/** Polyline offset sideways in plan by `o` (for channels and pipes). */
function offset(pts: Pt[], o: number): Pt[] {
  return pts.map((p, i) => {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
    const dx = b[0] - a[0], dy = b[1] - a[1], k = Math.hypot(dx, dy) || 1;
    return [p[0] - (dy / k) * o, p[1] + (dx / k) * o];
  });
}
const line = (pts: Pt[], z = 0) => poly(pts.map(([x, y]) => [x, y, z]), false);

// ---------- the scene ----------
const oldR = (t: number) => 7.6 + 0.6 * Math.sin(2 * t + 0.5) + 0.4 * Math.cos(3 * t);
const nowR = (t: number) => 4.4 + 0.5 * Math.sin(2 * t + 1) + 0.3 * Math.cos(3 * t - 0.4);

export function buildScene() {
  // ground plate with a faint 2-unit grid and 0.8-unit thickness
  const plate = {
    top: poly([[0, 0], [24, 0], [24, 24], [0, 24]]),
    sides: poly([[0, 24, 0], [24, 24, 0], [24, 24, -0.8], [0, 24, -0.8]]) + poly([[24, 0, 0], [24, 24, 0], [24, 24, -0.8], [24, 0, -0.8]]),
    grid: Array.from({ length: 11 }, (_, i) => (i + 1) * 2).map((g) => poly([[g, 0], [g, 24]], false) + poly([[0, g], [24, g]], false)).join(""),
  };

  // lake: the old shoreline (dashed), today's water and three depth contours below it
  const lake = {
    old: blob(12, 13, oldR),
    water: blob(13, 14, nowR, -0.12),
    contours: [0.74, 0.5, 0.26].map((k, i) => blob(13.2, 14.2, (t) => nowR(t) * k, -0.3 - i * 0.22)).join(""),
  };

  // 001 built over: towers and a long low terminal on the former lake bed
  const builtBoxes = [
    box(8.2, 6.6, 2.0, 1.4, 1.6),
    box(10.0, 6.0, 1.4, 1.2, 1.0),
    box(6.0, 8.2, 1.6, 1.6, 3.4),
    box(5.0, 10.6, 1.4, 1.8, 2.2),
    box(6.2, 10.2, 2.4, 0.9, 0.5, 9),
  ].sort((a, b) => a.depth - b.depth);
  const built = { boxes: builtBoxes, tagAt: P(6.8, 9, 4.2) };

  // 002 cut off: an upstream pond feeding the lake through a channel; a raised road cuts it
  const pond = blob(21.6, 2.6, (t) => 1.5 + 0.2 * Math.sin(3 * t));
  const ch: Pt[] = [[20.5, 3.9], [19.3, 5.4], [18.0, 7.2], [16.6, 9.0], [15.6, 10.4]];
  const cut = 2; // channel index where the road crosses
  const up = ch.slice(0, cut + 1), down = ch.slice(cut);
  const roadDir: Pt = [0.81, 0.585], n: Pt = [-0.585, 0.81], c0: Pt = [18.6, 6.3];
  const ra: Pt = [c0[0] - roadDir[0] * 10.8, c0[1] - roadDir[1] * 10.8], rb: Pt = [c0[0] + roadDir[0] * 6.6, c0[1] + roadDir[1] * 6.6];
  const edge = (s: number): Pt[] => [[ra[0] + n[0] * s, ra[1] + n[1] * s], [rb[0] + n[0] * s, rb[1] + n[1] * s]];
  const [a1, b1] = edge(-0.75), [a2, b2] = edge(0.75);
  const road = {
    top: poly([[a1[0], a1[1], 0.3], [b1[0], b1[1], 0.3], [b2[0], b2[1], 0.3], [a2[0], a2[1], 0.3]]),
    side: poly([[a2[0], a2[1], 0], [b2[0], b2[1], 0], [b2[0], b2[1], 0.3], [a2[0], a2[1], 0.3]]),
    lanes: line(edge(0), 0.3),
  };
  const channel = {
    pond,
    upL: line(offset(up, -0.32)), upR: line(offset(up, 0.32)), upFlow: line(up, 0.02),
    downL: line(offset(down, -0.32)), downR: line(offset(down, 0.32)),
    road,
    cutAt: P(c0[0], c0[1], 0.3),
    tagAt: P(20.4, 4.6, 1.2),
  };

  // 003 sewage: a block on the far bank with an outfall pipe into the water, froth on the surface
  const outBox = box(1.6, 19.4, 2.0, 2.0, 1.8);
  const pipe: Pt[] = [[3.6, 20.0], [6.4, 18.4], [9.6, 16.6]];
  const mouth = P(9.6, 16.6, 0.18);
  const froth = [[10.4, 16.2, 9], [11.2, 15.6, 6], [10.1, 15.3, 5], [11.8, 16.6, 7], [12.4, 15.2, 4], [10.9, 17.0, 4], [11.6, 14.6, 3]]
    .map(([x, y, r]) => { const [X, Y] = P(x, y, -0.1); return { x: X, y: Y, r }; });
  const sewage = { box: outBox, pipeA: line(offset(pipe, -0.18), 0.18), pipeB: line(offset(pipe, 0.18), 0.18), mouth, froth, tagAt: P(3, 20, 3) };

  // 004 rain: a cloud over the basin, falling rain and a level gauge standing in the water
  const [gx, gy] = [14.2, 13.0];
  const gauge = {
    pole: poly([[gx, gy, -0.5], [gx, gy, 3.0]], false),
    ticks: Array.from({ length: 8 }, (_, i) => { const [x, y] = P(gx, gy, -0.2 + i * 0.4); return `M${f(x)} ${f(y)}h${i % 2 ? 6 : 11}`; }).join(""),
    levelLow: P(gx, gy, 0.1), levelHigh: P(gx, gy, 1.9),
  };
  const cloudAt: Pt = [700, 40];
  const rain = Array.from({ length: 16 }, (_, i) => ({ x: cloudAt[0] + 24 + i * 11 + (i % 3) * 3, y: cloudAt[1] + 70 + (i % 4) * 18, len: 22 + (i % 3) * 8, delay: (i * 0.137) % 1 }));
  const weather = { cloudAt, rain, gauge, tagAt: P(gx, gy, 3.2) };

  // trees on the near bank, for scale
  const trees = [[19, 19], [20.6, 17.8], [17.6, 21.2], [21.6, 20.6], [3.2, 4.2], [2.2, 6.4]].map(([x, y]) => ({ trunk: poly([[x, y, 0], [x, y, 0.8]], false), crown: P(x, y, 1.25) }));

  return { plate, lake, built, channel, sewage, weather, trees };
}

export type Scene = ReturnType<typeof buildScene>;
