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

/** Largest {date, value} in a {date: number} series, or null. */
export function peakOf(series) {
  const e = Object.entries(series || {}).filter(([d, v]) => validDate(d) && isNum(v));
  if (!e.length) return null;
  const [date, value] = e.reduce((best, x) => (x[1] > best[1] ? x : best));
  return { date, value };
}
/** The change window (summary.changes entry) to headline: the one spanning `event` if any, else the largest. */
export function headlineChange(summary, event) {
  const ch = (summary?.changes || []).filter(c => validDate(c.date_a) && validDate(c.date_b) && isNum(c.inc_km2) && isNum(c.dec_km2));
  if (!ch.length) return null;
  return (validDate(event) && ch.find(c => c.date_a < event && event <= c.date_b))
    || ch.reduce((best, c) => (c.inc_km2 + c.dec_km2 > best.inc_km2 + best.dec_km2 ? c : best));
}
/** Before/after passes for a Story swipe: the passes bracketing `event` (for a fire, "after" is the pass with the
  * most HV drop), else the headline change window, else first/last analysed pass. */
export function storyPair(summary, event, kind) {
  const dates = [...new Set((summary?.dates || []).filter(validDate))].sort();
  if (dates.length < 2) return null;
  if (kind === 'drying') { // first vs last pass; with radar water usable, the pass with the least open water
    if (summary?.water_rules === false) return [dates[0], dates.at(-1)];
    const low = Object.entries(summary?.water_km2 || {}).filter(([d, v]) => validDate(d) && isNum(v)).sort((x, y) => x[1] - y[1])[0];
    if (low && low[0] > dates[0]) return [dates[0], low[0]];
  }
  if (kind === 'melt') { // last dry-winter reference pass vs the pass with the most wet snow
    const peak = peakOf(summary?.melt_km2), ref = (summary?.provenance?.melt_ref || []).filter(validDate).sort().at(-1);
    if (peak && ref && ref < peak.date) return [ref, peak.date];
  }
  const i = validDate(event) ? dates.findIndex(d => d >= event) : -1;
  if (i > 0) {
    const burn = kind === 'fire' ? peakOf(summary?.burn_km2) : null;
    return [dates[i - 1], burn && burn.date > dates[i - 1] ? burn.date : dates[i]];
  }
  const c = headlineChange(summary, null);
  return c ? [c.date_a, c.date_b] : [dates[0], dates.at(-1)];
}
/** summary.driver_km2 folded into groups ([{key, label, drivers}]); anything unlisted (bar "uncertain") goes to "other". */
export function driverGroupsOf(driverKm2, groups) {
  const km2 = Object.fromEntries(Object.entries(driverKm2 || {}).filter(([, v]) => isNum(v) && v > 0));
  const listed = new Set(groups.flatMap(g => g.drivers));
  const out = groups.map(g => ({ key: g.key, label: g.label, parts: g.drivers.filter(d => km2[d]).map(d => [d, km2[d]]) }));
  const other = Object.keys(km2).filter(d => !listed.has(d) && d !== 'uncertain').map(d => [d, km2[d]]);
  if (other.length) out.push({ key: 'other', label: 'Other', parts: other });
  for (const g of out) g.km2 = g.parts.reduce((s, [, v]) => s + v, 0);
  const uncertain = km2.uncertain || 0, known = out.reduce((s, g) => s + g.km2, 0);
  return { groups: out.filter(g => g.km2 > 0), uncertain, known, total: known + uncertain };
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

// ---- Honesty / normalisation helpers (lane UI) ----
/** String or array of strings -> array of non-empty strings (API fields drift between the two shapes). */
export function asList(v) {
  const list = Array.isArray(v) ? v : typeof v === 'string' ? [v] : [];
  return list.filter(x => typeof x === 'string' && x.trim());
}
/** 'real' only when the dataset record says so; demo/synthetic or a missing record are never shown as real. */
export function provenanceOf(dataset) {
  if (!dataset || typeof dataset !== 'object') return 'unknown';
  return dataset.mode === 'demo' || dataset.synthetic === true ? 'synthetic' : 'real';
}
/** Date pair the change layer covers: availability first, else the single summary.changes item; null when unknown. */
export function changePairOf(availability, summary) {
  const info = availability?.layers?.change;
  if (validDate(info?.date_a) && validDate(info?.date_b)) return [info.date_a, info.date_b];
  const items = (Array.isArray(summary?.changes) ? summary.changes : []).filter(c => validDate(c?.date_a) && validDate(c?.date_b));
  return items.length === 1 ? [items[0].date_a, items[0].date_b] : null;
}
/** True when a data gap [start, end, reason] falls between the two dates. */
export function pairSpansGap(a, b, gaps) {
  if (!validDate(a) || !validDate(b)) return false;
  const [lo, hi] = [a, b].sort();
  return (gaps || []).some(g => Array.isArray(g) && validDate(g[0]) && validDate(g[1]) && dayNum(g[0]) < dayNum(hi) && dayNum(g[1]) > dayNum(lo));
}
/** Message for a failed spot-chart request, keyed on the API's `detail` text rather than assuming one cause. */
export function spotErrorMessage(error) {
  const detail = String(error?.message || '');
  if (error?.status !== 404) return `Could not load this location: ${detail}`;
  if (/swath/i.test(detail)) return 'That spot is outside the radar swath, so there’s no data there.';
  if (/outside|coverage/i.test(detail)) return 'That spot is outside the data for this area. Click inside the area’s data.';
  if (/unknown|aoi|area/i.test(detail)) return 'The server does not know this study area (it may have been removed). Reload the page.';
  return `No data for that spot${detail ? ` (${detail})` : ''}.`;
}

// ---- Flood check points (lane UI) ----
/** Single-pixel HH drop (dB, positive) at/above which a check point counts as a drop. Set by the UI task brief, not config.py. */
export const CHECK_DROP_DB = 3;
const isBbox = b => Array.isArray(b) && b.length === 4 && b.every(isNum) && b[0] < b[2] && b[1] < b[3];
/** [lon0,lat0,lon1,lat1] -> [[west,south],[east,north]] for map.fitBounds, or null when invalid. */
export function bboxBounds(bbox) { return isBbox(bbox) ? [[bbox[0], bbox[1]], [bbox[2], bbox[3]]] : null; }
/** Closed GeoJSON ring for a bbox, or null. */
export function bboxRing(bbox) {
  return isBbox(bbox) ? [[bbox[0], bbox[1]], [bbox[2], bbox[1]], [bbox[2], bbox[3]], [bbox[0], bbox[3]], [bbox[0], bbox[1]]] : null;
}
const datePair = v => (Array.isArray(v) && v.length === 2 && validDate(v[0]) && validDate(v[1]) ? [v[0], v[1]] : null);
/** Valid check points of an AOI record, ordered by rank. Absent / malformed `checkpoints` -> []. */
export function checkpointsOf(aoi) {
  const raw = Array.isArray(aoi?.checkpoints) ? aoi.checkpoints : [];
  const out = [];
  raw.forEach((item, i) => {
    if (!item || typeof item !== 'object' || !isBbox(item.bbox) || item.id == null) return;
    const [w, s, e, n] = item.bbox;
    const point = Array.isArray(item.point) && item.point.length === 2 && item.point.every(isNum) ? item.point : [(w + e) / 2, (s + n) / 2];
    const rank = isNum(item.rank) ? item.rank : i + 1, check = item.check && typeof item.check === 'object' ? item.check : {};
    out.push({
      ...item, id: String(item.id), rank, point, bbox: item.bbox.slice(),
      name: typeof item.name === 'string' && item.name ? item.name : `Check point ${rank}`,
      country: typeof item.country === 'string' ? item.country : '',
      status: typeof item.status === 'string' && item.status ? item.status : 'candidate',
      evidence: item.evidence && typeof item.evidence === 'object' ? item.evidence : {},
      waterDates: datePair(check.water_dates), changePair: datePair(check.change_pair),
      recoveryDate: validDate(check.recovery_date) ? check.recovery_date : null,
      expect: typeof check.expect === 'string' ? check.expect : '',
      realCheck: realCheckOf(item.real_check),
    });
  });
  return out.sort((a, b) => a.rank - b.rank);
}
/** Recorded check against the real GCOV stack: {checkedOn, pinDhhDb, waterPct [before, after], result} or null. */
export function realCheckOf(rc) {
  if (!rc || typeof rc !== 'object' || !validDate(rc.checked_on) || !isNum(rc.pin_dhh_db)) return null;
  const w = Array.isArray(rc.water_pct) && rc.water_pct.length === 2 && rc.water_pct.every(isNum) ? rc.water_pct.slice() : null;
  const result = rc.result === 'supported' || rc.result === 'not_confirmed' ? rc.result : null;
  return result ? { checkedOn: rc.checked_on, pinDhhDb: rc.pin_dhh_db, waterPct: w, result } : null;
}
/** Badge text + class for a check point's status ("supported" / "not_confirmed" / anything else = candidate). */
export function checkpointBadge(status) {
  if (status === 'supported') return { text: 'SUPPORTED', cls: 'b-ok' };
  if (status === 'not_confirmed') return { text: 'NOT CONFIRMED', cls: 'b-err' };
  if (status === 'partial') return { text: 'PARTLY SEEN', cls: 'b-est' };
  if (status === 'unclear') return { text: 'TOO CLOUDY', cls: 'b-cand' };
  return { text: 'CANDIDATE', cls: 'b-cand' };
}
/** e.g. "Real-data check 14 Nov 2026: HH at pin −5.0 dB · water in box 9 → 40 % (estimate)"; '' if none recorded. */
export function checkpointRealCheckLine(item) {
  const rc = item?.realCheck;
  if (!rc) return '';
  const d = fmtDate(rc.checkedOn);
  const sign = rc.pinDhhDb > 0 ? '+' : rc.pinDhhDb < 0 ? '−' : '';
  const parts = [`HH at pin ${sign}${Math.abs(rc.pinDhhDb).toFixed(1)} dB`];
  if (rc.waterPct) parts.push(`water in box ${Math.round(rc.waterPct[0])} → ${Math.round(rc.waterPct[1])} % (estimate)`);
  return `Real-data check ${d}: ${parts.join(' · ')}`;
}
const km = v => v.toLocaleString('en-US', { maximumFractionDigits: 1 });
/** One-line evidence summary, e.g. "Radar: 18 km² darker · Sentinel-2 water 8.6 → 18.7 km²"; only parts that exist. */
export function checkpointEvidenceLine(item) {
  const ev = item?.evidence || {}, parts = [];
  if (isNum(ev.nisar_dark_km2)) parts.push(`Radar: ${km(ev.nisar_dark_km2)} km² darker`);
  const b = ev.s2_before?.water_km2, a = ev.s2_after?.water_km2;
  if (isNum(b) && isNum(a)) parts.push(`Sentinel-2 water ${km(b)} → ${km(a)} km²`);
  return parts.join(' · ');
}
const pct = v => `${Math.round(v)}%`;
const sgnDb = v => `${v < 0 ? '−' : '+'}${Math.abs(v).toFixed(1)} dB`;
/** NISAR side of a generated check point, e.g. "NISAR HV −3.9 dB (median) · 62% of the box changed". '' if absent. */
export function checkpointRadarLine(item) {
  const r = item?.radar;
  if (!r || !isNum(r.changed_pct)) return '';
  const v = r.layer === 'hv' ? r.dhv_db : r.dhh_db;
  return `NISAR ${String(r.layer || 'hh').toUpperCase()} ${isNum(v) ? `${sgnDb(v)} (median) · ` : ''}${pct(r.changed_pct)} of the box changed`;
}
/** Sentinel-2 side, worded per kind of event. '' if there is no optical measurement. */
export function checkpointOpticalLine(item) {
  const o = item?.optical, k = item?.kind;
  if (!o || !isNum(o.changed_pct)) return '';
  const tail = isNum(o.clear_pct) && o.clear_pct < 90 ? ` · ${pct(o.clear_pct)} cloud-free` : '';
  if (k === 'burn') return `Sentinel-2 dNBR: ${pct(o.changed_pct)} burned${isNum(o.moderate_pct) ? `, ${pct(o.moderate_pct)} moderate or worse` : ''}${isNum(o.median) ? ` (median ${o.median.toFixed(2)})` : ''}${tail}`;
  if (k === 'flood' || k === 'drying') return `Sentinel-2 water ${pct(o.index_before)} → ${pct(o.index_after)} of the box${tail}`;
  if (k === 'melt') return `Sentinel-2 surface ${pct(o.changed_pct)} darker by ≥25% (brightness ${o.index_before?.toFixed(2)} → ${o.index_after?.toFixed(2)})${tail}`;
  if (k === 'snow') return `Sentinel-2 snow ${pct(o.index_before)} → ${pct(o.index_after)} of the box${tail}`;
  if (k === 'debris') return `Sentinel-2 vegetation (NDVI) ${o.index_before.toFixed(2)} → ${o.index_after.toFixed(2)} · green cover lost on ${pct(o.changed_pct)}${tail}`;
  if (k === 'eruption') return `Sentinel-2 surface contrast ${o.contrast_before?.toFixed(2)} → ${o.contrast_after?.toFixed(2)} · ${pct(o.changed_pct)} changed by ≥25%${tail}`;
  return `Sentinel-2 change on ${pct(o.changed_pct)} of the box${tail}`;
}

/**
 * Single-pixel verdict from a spot series: HH on `d1` minus HH on `d0`.
 * status 'drop' (delta <= -CHECK_DROP_DB), 'none', or 'nodata' (date missing from the series or null/NaN there).
 */
export function checkpointVerdict(series, d0, d1) {
  const dates = Array.isArray(series?.dates) ? series.dates : [], hh = Array.isArray(series?.hh) ? series.hh : [];
  const at = d => { const i = dates.indexOf(d); return i >= 0 && isNum(hh[i]) ? hh[i] : null; };
  const v0 = at(d0), v1 = at(d1);
  if (v0 == null || v1 == null) return { status: 'nodata', delta: null, hh0: v0, hh1: v1 };
  const delta = v1 - v0;
  return { status: delta <= -CHECK_DROP_DB ? 'drop' : 'none', delta, hh0: v0, hh1: v1 };
}
export const fmtDeltaDb = d => (isNum(d) ? `${d < 0 ? '−' : '+'}${Math.abs(d).toFixed(1)} dB` : 'n/a');
export function verdictLabel(v) {
  return v.status === 'drop' ? `drop found (≥${CHECK_DROP_DB} dB)` : v.status === 'none' ? 'no clear drop' : 'no data on one of the dates (stripe or gap)';
}
