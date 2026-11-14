// Generated with AI assistance (pi/GPT) — reviewed by lane B / pending human review
export function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value == null || value === false) continue;
    if (key === 'class' || key === 'className') el.className = value;
    else if (key.startsWith('on') && typeof value === 'function') el.addEventListener(key.slice(2).toLowerCase(), value);
    else el.setAttribute(key, value === true ? '' : String(value));
  }
  function append(child) {
    if (Array.isArray(child)) child.forEach(append);
    else if (child != null && child !== false) el.append(typeof child === 'object' ? child : document.createTextNode(String(child)));
  }
  kids.forEach(append);
  return el;
}

export async function api(path, opts = {}) {
  const response = await fetch(path, opts);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const detail = typeof body.detail === 'string' ? body.detail : response.statusText || `HTTP ${response.status}`;
    const error = new Error(detail);
    error.status = response.status;
    throw error;
  }
  return response;
}
export async function getJSON(path) { return (await api(path)).json(); }
export async function postJSON(path, body) {
  return (await api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })).json();
}

// ---- Pure helpers for the Dance / Story views (lane UI; tested in nisar-ui.test.cjs) ----
const MONTHS = ['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'];
export const dayNum = date => Date.parse(`${date}T00:00:00Z`) / 86400000;
export const validDate = date => typeof date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(date) && Number.isFinite(dayNum(date))
  && new Date(dayNum(date) * 86400000).toISOString().slice(0, 10) === date;
export const daysBetween = (a, b) => Math.round(dayNum(b) - dayNum(a));
export function fmtShort(date) { return validDate(date) ? `${date.slice(8, 10)} ${MONTHS[Number(date.slice(5, 7)) - 1]}` : '—'; }
export function fmtDate(date) { return validDate(date) ? `${fmtShort(date)} ${date.slice(0, 4)}` : '—'; }
export const isNum = v => typeof v === 'number' && Number.isFinite(v);

/** Mission gaps plus any revisit interval longer than `maxDays`, deduplicated, as [start, end, reason]. */
export function timelineGaps(dates, modeGaps = [], maxDays = 13) {
  const out = [], seen = new Set();
  const add = gap => {
    if (!Array.isArray(gap) || !validDate(gap[0]) || !validDate(gap[1])) return;
    const key = `${gap[0]}|${gap[1]}`; if (seen.has(key)) return; seen.add(key);
    out.push([gap[0], gap[1], typeof gap[2] === 'string' && gap[2] ? gap[2] : 'No usable data']);
  };
  (modeGaps || []).forEach(add);
  const sorted = [...new Set((dates || []).filter(validDate))].sort();
  sorted.slice(1).forEach((date, i) => {
    if (daysBetween(sorted[i], date) > maxDays) {
      const covered = out.some(([a, b]) => dayNum(a) < dayNum(date) && dayNum(b) > dayNum(sorted[i]));
      if (!covered) add([sorted[i], date, 'No acquisitions between these passes']);
    }
  });
  return out;
}

export function waterEntries(summary) {
  return Object.entries(summary?.water_km2 || {}).filter(([d, v]) => validDate(d) && isNum(v)).sort(([a], [b]) => a.localeCompare(b));
}
/** Peak estimated open water, with its ratio to the first pass (null if the first pass is 0). */
export function peakWater(summary) {
  const entries = waterEntries(summary);
  if (!entries.length) return null;
  const [date, value] = entries.reduce((best, item) => item[1] > best[1] ? item : best);
  const first = entries[0][1];
  return { date, value, first: entries[0][0], ratio: first > 0 && entries[0][0] !== date ? value / first : null };
}
/** Before / peak / after pass dates for a guided chapter, derived from the measured water series. */
export function storySteps(summary) {
  const entries = waterEntries(summary), peak = peakWater(summary);
  if (!peak) return { before: null, peak: null, after: null };
  const i = entries.findIndex(([d]) => d === peak.date);
  return { before: i > 0 ? entries[i - 1][0] : null, peak: peak.date, after: i < entries.length - 1 ? entries.at(-1)[0] : null };
}

export function explanationOf(feature) {
  let e = feature?.properties?.explanation;
  if (typeof e === 'string') { try { e = JSON.parse(e); } catch { e = null; } }
  return e && typeof e === 'object' ? e : {};
}
export function driverOf(feature) {
  const d = explanationOf(feature).driver;
  return typeof d === 'string' && d ? d : 'uncertain';
}
/** Event features sorted by area (largest first) with stable display ids R-01, R-02… */
export function regionList(fc) {
  const feats = Array.isArray(fc?.features) ? fc.features : [];
  return feats.map((feature, idx) => ({ feature, idx, area: isNum(feature?.properties?.area_km2) ? feature.properties.area_km2 : -1 }))
    .sort((a, b) => b.area - a.area || a.idx - b.idx)
    .map((r, i) => ({ ...r, id: `R-${String(i + 1).padStart(2, '0')}` }));
}
function polygonsOf(geometry) {
  if (geometry?.type === 'Polygon') return [geometry.coordinates];
  if (geometry?.type === 'MultiPolygon') return geometry.coordinates;
  return [];
}
function ringContains(ring, x, y) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
/** Index into `regions` of the smallest region whose polygon (holes respected) contains lon/lat, else -1. Bboxes are cached on the region. */
export function regionAt(regions, lon, lat) {
  let best = -1;
  regions.forEach((r, pos) => {
    if (!r.bbox) {
      const b = [Infinity, Infinity, -Infinity, -Infinity];
      for (const poly of polygonsOf(r.feature?.geometry)) for (const [x, y] of poly[0] || []) { b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y); }
      r.bbox = b;
    }
    const b = r.bbox;
    if (lon < b[0] || lon > b[2] || lat < b[1] || lat > b[3]) return;
    if (best >= 0 && regions[best].area <= r.area) return;
    if (polygonsOf(r.feature.geometry).some(([outer, ...holes]) => outer && ringContains(outer, lon, lat) && !holes.some(hole => ringContains(hole, lon, lat)))) best = pos;
  });
  return best;
}
/** Heuristic confidence (0..1) as filled segments out of five; null when unavailable. */
export function confidenceSegments(conf) { return isNum(conf) ? Math.round(Math.max(0, Math.min(1, conf)) * 5) : null; }

/** Round scale-bar distance (1/2/5 × 10^n metres) that fits within maxPx. */
export function niceScale(metersPerPx, maxPx = 96) {
  const maxM = metersPerPx * maxPx;
  const pow = 10 ** Math.floor(Math.log10(maxM));
  const m = [5, 2, 1].map(k => k * pow).find(v => v <= maxM) || pow;
  return { px: Math.round(m / metersPerPx), label: m >= 1000 ? `${m / 1000} km` : `${m} m` };
}
const lonToPx = (lon, z) => (lon + 180) / 360 * 256 * 2 ** z;
const latToPx = (lat, z) => { const r = lat * Math.PI / 180; return (1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * 256 * 2 ** z; };
/** Tile mosaic for a thumbnail: zoom (6–16) where the bbox is ≤ 512 px wide, the bbox in world pixels, and covering tiles. */
export function tilesForBbox(bbox) {
  const [w, s, e, n] = bbox;
  let z = 16;
  while (z > 6 && (lonToPx(e, z) - lonToPx(w, z) > 512 || latToPx(s, z) - latToPx(n, z) > 512)) z--;
  const x0 = lonToPx(w, z), x1 = lonToPx(e, z), y0 = latToPx(n, z), y1 = latToPx(s, z);
  const tiles = [];
  for (let ty = Math.floor(y0 / 256); ty <= Math.floor((y1 - 1e-9) / 256); ty++) {
    for (let tx = Math.floor(x0 / 256); tx <= Math.floor((x1 - 1e-9) / 256); tx++) tiles.push({ x: tx, y: ty, px: tx * 256, py: ty * 256 });
  }
  return { z, view: [x0, y0, x1 - x0, y1 - y0], tiles };
}

// ---- Timeline / compare helpers (lane UI) ----
export const addDays = (date, n) => new Date((dayNum(date) + n) * 86400000).toISOString().slice(0, 10);
/** Estimate only: NISAR repeats a track every 12 days. */
export const nextPassEstimate = last => (validDate(last) ? addDays(last, 12) : null);
const SWIPE_KEYS = { ArrowLeft: -5, ArrowRight: 5, PageDown: -10, PageUp: 10 };
export const swipeDelta = key => (Object.hasOwn(SWIPE_KEYS, key) ? SWIPE_KEYS[key] : null);
const inGap = (date, gaps) => (gaps || []).some(([a, b]) => dayNum(a) < dayNum(date) && dayNum(date) < dayNum(b));
/** Nearest real pass to a position (0-100 % of the first→last span); passes inside an outage gap are skipped. */
export function snapToPass(dates, gaps, pct) {
  const list = [...new Set((dates || []).filter(validDate))].sort().filter(d => !inGap(d, gaps));
  if (!list.length) return null;
  const first = dayNum(list[0]), last = dayNum(list.at(-1));
  const target = first + Math.max(0, Math.min(100, pct)) / 100 * (last - first);
  return list.reduce((best, d) => (Math.abs(dayNum(d) - target) < Math.abs(dayNum(best) - target) ? d : best));
}
/** Compare date chips: real passes in order, plus one disabled gap entry where an outage falls between two passes. */
export function compareChips(dates, gaps) {
  const sorted = [...new Set((dates || []).filter(validDate))].sort(), out = [], used = new Set();
  sorted.forEach((date, i) => {
    if (i > 0) {
      for (const [a, b, why] of gaps || []) {
        const key = `${a}|${b}`;
        if (!used.has(key) && dayNum(a) < dayNum(date) && dayNum(b) > dayNum(sorted[i - 1])) { used.add(key); out.push({ gap: true, reason: why, from: a, to: b }); break; }
      }
    }
    out.push({ date });
  });
  return out;
}
