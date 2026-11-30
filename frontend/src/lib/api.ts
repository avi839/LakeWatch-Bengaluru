// Typed client for the LakeWatch API (src/lakewatch/api/main.py, docs/API.md).
// All requests go to API_BASE: VITE_API_URL if set, /api on localhost (proxied to the API by Vite),
// otherwise the deployed API from src/config.ts.
import { DEPLOYED_API_URL } from "@/config";

const isLocal = typeof location !== "undefined" && ["localhost", "127.0.0.1", "[::1]"].includes(location.hostname);
const configured = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "");
export const API_BASE = configured || (isLocal ? "/api" : DEPLOYED_API_URL);

export type Direction = "decline" | "increase" | "none" | "not tested";

export interface Summary {
  lake_outlines: number;
  lakes_with_usable_data: number;
  lakes_never_held_water: number;
  lakes_trend_tested: number;
  significant_decline: number;
  significant_increase: number;
  no_clear_trend: number;
  significant_decline_fdr: number;
  significant_increase_fdr: number;
  expected_false_positives_at_alpha: number;
  persistent_loss_lakes: number;
  window_labels: string[];
  window_net_change_ha: number[];
  window_lost_gt_threshold: number[];
  perm_water_km2_early: number;
  perm_water_km2_late: number;
  tot_water_km2_early: number;
  tot_water_km2_late: number;
  study_years: [number, number];
  n_study_years: number;
  rain_adjust_source: string;
  pixel_year_rows: number;
}

export interface Insight {
  id: string;
  title: string;
  text: string;
  figures: string[];
  data: Record<string, unknown>;
}

export interface LakeListItem {
  lake_id: number;
  name: string;
  valley: string | null;
  custodian: string | null;
  ward: string | null;
  lon: number;
  lat: number;
  area_ha: number;
  tested: boolean;
  status: string;
  direction: Direction;
  direction_fdr: Direction;
  persistent_loss: boolean;
  slope_pp_yr: number | null;
  slope_lo: number | null;
  slope_hi: number | null;
  q_mk: number | null;
  early_share: number | null;
  late_share: number | null;
  change_pp: number | null;
  change_ha: number | null;
  cp_year: number | null;
}

export interface TimeSeries {
  years: number[];
  water_pct: (number | null)[];
  permanent_pct: (number | null)[];
  usable: boolean[];
}

export interface LakeDetail extends LakeListItem {
  ward_no?: number | null;
  dist_centre_km?: number | null;
  n_pix?: number;
  usable_years?: number;
  peak_share?: number;
  n_years?: number | null;
  first_year?: number | null;
  last_year?: number | null;
  mean_pct?: number | null;
  max_pct?: number | null;
  tau?: number | null;
  p_mk?: number | null;
  p_mmk?: number | null;
  q_mmk?: number | null;
  boot_lo?: number | null;
  boot_hi?: number | null;
  cp_p?: number | null;
  step_before?: number | null;
  step_after?: number | null;
  adj_slope?: number | null;
  adj_lo?: number | null;
  adj_hi?: number | null;
  adj_p?: number | null;
  rain_beta?: number | null;
  rain_r2?: number | null;
  rain_adjust_source?: string | null;
  timeseries: TimeSeries | null;
}

export interface LakesResponse { total: number; limit: number; offset: number; items: LakeListItem[]; }

export interface LedgerRow { group: string; n_lakes: number; n_decline: number; n_increase: number; loss_ha: number; gain_ha: number; net_change_ha: number; }
export interface ChangePoint { lake_id: number; name: string; area_ha: number; cp_year: number | null; cp_p: number | null; step_before: number | null; step_after: number | null; }
export interface WindowChange { lake_id: number; early: number; late: number; change_pp: number; net_ha: number; window: number; window_label: string; }
export interface SensitivityRow { variant: string; lakes_tested: number; sig_decline: number; sig_increase: number; persistent_loss: number; net_change_ha_window1: number; }
export interface CityYear { year: number; n: number; nodata: number; seasonal: number; permanent: number; valid_pct: number; perm_km2: number; seas_km2: number; tot_km2: number; }
export interface LayersInfo { bounds: { west: number; south: number; east: number; north: number }; shape: [number, number]; years: number[]; classes: Record<string, string>; }
export interface Monitoring { available: boolean; message?: string; items?: Record<string, unknown>[]; }

export type LakeFeatureProps = LakeDetail & { rain_adjust_source?: string };
export type Ring = [number, number][];
export type LakeGeometry = { type: "Polygon"; coordinates: Ring[] } | { type: "MultiPolygon"; coordinates: Ring[][] };
export interface LakeFeature { type: "Feature"; geometry: LakeGeometry; properties: LakeFeatureProps; }
export interface LakesGeoJSON { type: "FeatureCollection"; features: LakeFeature[]; }

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
  /** 0 = the API could not be reached at all; 503 = the pipeline outputs are missing. */
  get kind(): "offline" | "no-data" | "not-found" | "other" {
    if (this.status === 0) return "offline";
    if (this.status === 503) return "no-data";
    if (this.status === 404) return "not-found";
    return "other";
  }
}

const cache = new Map<string, Promise<unknown>>();

async function request<T>(path: string, { fresh = false } = {}): Promise<T> {
  const url = API_BASE + path;
  if (!fresh && cache.has(url)) return cache.get(url) as Promise<T>;
  const p = (async () => {
    let res: Response;
    try {
      res = await fetch(url, { headers: { Accept: "application/json" } });
    } catch {
      throw new ApiError(0, "The LakeWatch API is not reachable.");
    }
    if (!res.ok) {
      let detail = res.statusText;
      let fromApi = false;
      try { detail = (await res.json()).detail ?? detail; fromApi = true; } catch { /* not JSON */ }
      // A dev proxy answers 500/502/504 without a JSON body when nothing listens on the API port
      const offline = !fromApi && [500, 502, 503, 504].includes(res.status);
      throw new ApiError(offline ? 0 : res.status, String(detail));
    }
    return (await res.json()) as T;
  })();
  cache.set(url, p);
  p.catch(() => cache.delete(url));
  return p;
}

function qs(params: Record<string, string | number | boolean | null | undefined>) {
  const s = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== null && v !== "") s.set(k, String(v));
  const out = s.toString();
  return out ? `?${out}` : "";
}

export interface LakeQuery {
  search?: string; valley?: string; custodian?: string; direction?: Direction | ""; min_area_ha?: number;
  tested_only?: boolean; persistent_loss?: boolean | null; sort?: string; desc?: boolean; limit?: number; offset?: number;
}

export const api = {
  health: () => request<{ status: string; has_trends: boolean }>("/health", { fresh: true }),
  summary: () => request<Summary>("/summary"),
  insights: () => request<Insight[]>("/insights"),
  lakes: (q: LakeQuery = {}) => request<LakesResponse>("/lakes" + qs({ limit: 1000, ...q } as Record<string, string | number | boolean | null | undefined>)),
  lake: (id: number) => request<LakeDetail>(`/lakes/${id}`),
  geojson: () => request<LakesGeoJSON>("/lakes.geojson"),
  valleys: () => request<LedgerRow[]>("/valleys"),
  custodians: () => request<LedgerRow[]>("/custodians"),
  wards: () => request<LedgerRow[]>("/wards"),
  changepoints: () => request<ChangePoint[]>("/changepoints"),
  windows: () => request<WindowChange[]>("/windows"),
  sensitivity: () => request<SensitivityRow[]>("/sensitivity"),
  city: () => request<CityYear[]>("/city/yearly"),
  layersInfo: () => request<LayersInfo>("/layers/info"),
  monitoring: () => request<Monitoring>("/monitoring/latest"),
  figures: () => request<{ files: string[] }>("/figures"),
};

/** Swagger UI of the API. It must be opened on the API origin itself (it loads /openapi.json from there). */
export const API_DOCS_URL = (import.meta.env.VITE_API_DOCS_URL as string | undefined)
  || (API_BASE === "/api" ? "http://127.0.0.1:8000/docs" : `${API_BASE}/docs`);

export const layerUrl = (year: number) => `${API_BASE}/layers/${year}.png`;
export const figureUrl = (name: string) => `${API_BASE}/figures/files/${encodeURIComponent(name)}`;
