import type { Direction } from "./api";

const nf = (d: number) => new Intl.NumberFormat("en-IN", { maximumFractionDigits: d, minimumFractionDigits: d });

export const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

export function num(v: number | null | undefined, digits = 0): string {
  return isNum(v) ? nf(digits).format(v) : "—";
}

export function signed(v: number | null | undefined, digits = 1): string {
  if (!isNum(v)) return "—";
  const s = nf(digits).format(Math.abs(v));
  return v > 0 ? `+${s}` : v < 0 ? `−${s}` : s;
}

export function pct(share: number | null | undefined, digits = 0): string {
  return isNum(share) ? `${nf(digits).format(share * 100)}%` : "—";
}

export function pval(p: number | null | undefined): string {
  if (!isNum(p)) return "—";
  if (p < 0.001) return "< 0.001";
  return p.toFixed(3);
}

export const pad3 = (n: number) => String(n).padStart(3, "0");

export const DIRECTION_LABEL: Record<Direction, string> = {
  decline: "Decline",
  increase: "Increase",
  none: "No clear trend",
  "not tested": "Not tested",
};

export const DIRECTION_COLOR: Record<Direction, string> = {
  decline: "#f1664d",
  increase: "#00d399",
  none: "#8a8b80",
  "not tested": "#3a3b33",
};

/** "Demo Decline Kere 01" -> short label for tight UI. */
export function shortName(name: string | null | undefined, max = 28): string {
  if (!name) return "Unnamed lake";
  return name.length > max ? name.slice(0, max - 1) + "…" : name;
}
