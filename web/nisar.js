// Generated with AI assistance (Claude Code) — reviewed by lane UI / pending human review
import {
  h, getJSON, validDate, dayNum, daysBetween, fmtDate, fmtShort, isNum, timelineGaps, waterEntries, peakWater,
  storySteps, explanationOf, driverOf, regionList, regionAt, confidenceSegments, niceScale, tilesForBbox,
  snapToPass, nextPassEstimate, swipeDelta, compareChips,
  asList, provenanceOf, changePairOf, pairSpansGap, spotErrorMessage,
  bboxBounds, bboxRing, checkpointsOf, checkpointEvidenceLine, checkpointVerdict, fmtDeltaDb, verdictLabel,
  checkpointBadge, checkpointRealCheckLine,
} from './common.js';
import { renderChart, renderWaterChart } from './chart.js';

const BASE = '/api/nisar';
const $ = id => document.getElementById(id);
const body = document.body;
const SVGNS = 'http://www.w3.org/2000/svg';
const fmt = (value, digits = 1) => isNum(value) ? value.toLocaleString('en-US', { maximumFractionDigits: digits, minimumFractionDigits: 0 }) : '—';
const signed = v => isNum(v) ? `${v < 0 ? '▼ −' : '▲ +'}${Math.abs(v).toFixed(1)} dB` : '—';
const titleCase = value => String(value).replaceAll('_', ' ').replace(/\b\w/g, c => c.toUpperCase());
const PASS_LAYERS = ['hh', 'hv', 'water', 'fv'];
const PERIOD_LAYERS = ['change', 'moves'];
const DERIVED = new Set(['water', 'fv', 'change', 'moves']);
const AGGREGATE = new Set(['change', 'moves']);
const CODES = { hh: 'HH', hv: 'HV', water: 'WATER MASK', fv: 'FLOODED VEG', change: 'CHANGE Δ', moves: 'YEARLY MOVE' };
// Proposed-driver colours (Nord Aurora/Frost). Uncertain is drawn dashed with no fill, never a confident colour.
const HH_UNDERLAY_OPACITY = 0.45; // derived layers draw over a dimmed HH image of the same pass for context
const SIGNIFICANT_AREA_KM2 = 0.5; // map shows only regions at/above this size by default; see eventLayers()
const DRIVERS = {
  'flooding': '#5E81AC', 'water receding': '#8FBCBB', 'flooded vegetation': '#81A1C1', 'biomass loss': '#BF616A',
  'crop growth': '#A3BE8C', 'harvest': '#EBCB8B', 'surface disturbance': '#B48EAD', 'uncertain': '#D8DEE9',
};
const MOVE_INFO = {
  steady: { hint: 'no real change', icon: 'M2 6 H20' },
  pulse: { hint: 'up, then back', icon: 'M2 9 H7 L11 2 L15 9 H20' },
  step: { hint: 'jumps and stays', icon: 'M2 9 H10 V3 H20' },
  cycle: { hint: 'seasonal rhythm', icon: 'M2 6 C5 0 8 0 11 6 S17 12 20 6' },
  irregular: { hint: 'no clear pattern', icon: 'M2 7 L5 3 L8 9 L10 4 L13 8 L16 2 L20 7' },
};
const ICON = {
  check: 'M5 12l5 5 9-10', warn: 'M12 3l10 18H2z M12 10v5M12 18h.01',
  download: 'M12 4v11M7 10l5 5 5-5M5 20h14', refresh: 'M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7',
};
// Unknown drivers (a driver string that is not in DRIVERS): handled ONE way everywhere (map, region list,
// evidence chip, counts) - drawn like "uncertain" (neutral colour, dashed, no fill) and named with
// "unknown driver" in text. Never given a confident colour. isKnownDriver() is the single test for this.
const isKnownDriver = d => Object.hasOwn(DRIVERS, d) && d !== 'uncertain';
const CP_COLOR = '#B48EAD'; // flood check points: distinct from every driver colour and from the cyan AOI box
const params = new URLSearchParams(location.search);
const SAMPLE = params.has('fixture') || params.has('sample');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const ms = n => (reducedMotion.matches ? 0 : n);          // animation duration, 0 when the user asks for reduced motion
const FADE_MS = 220, PLAY_STEP_MS = 850;

const state = {
  dataset: null, availability: null,
  aois: [], layers: {}, aoi: null, dates: [], summary: null, summaryStatus: 'none', modeGaps: [],
  map: null, compareMap: null, ready: false, generation: 0, pointGeneration: 0,
  events: { type: 'FeatureCollection', features: [] }, eventsStatus: 'none', regions: [], selected: -1,
  series: null, marker: null, timer: null, speed: 1, summaryCache: new Map(),
  layer: 'hh', date: null, outlines: false, comparing: false, compareLayer: 'hh', compareDate: null, swipe: 50,
  view: 'findings', toastKey: null, toastTimer: null,
  loaded: new Set(), preloading: false, preloadTotal: 0, na: new Set(), labels: [], radarSeq: 0, ranges: {}, synth: {}, folds: new Set(),
  spotCollapsed: false, attribution: null, storyKey: null, storyRefs: new Map(), compareCompact: false,
  checkpoints: [], cpOn: true, cpSelected: null, cpMarkers: [], seriesCp: null, spotPending: null,
};
const provenance = () => provenanceOf(state.dataset);
/** Tag for numbers derived from the data: "MEASURED" only when the dataset is confirmed real. */
const measuredTag = () => ({ real: 'MEASURED', synthetic: 'SYNTHETIC', unknown: 'UNVERIFIED' })[provenance()];
const isMobile = () => matchMedia('(max-width: 760px)').matches;
/** Label for the aggregate layers: the change layer covers ONE date pair (never "whole period"); yearly move is the whole record. */
function changePair() { return changePairOf(state.availability, state.summary); }
function periodLabel(layer) {
  if (layer !== 'change') return 'WHOLE PERIOD';
  const pair = changePair();
  return pair ? `${fmtShort(pair[0])} → ${fmtShort(pair[1])}` : 'CHANGE PAIR';
}
/** One-line announcement for screen readers (used instead of live regions that fire on every playback step). */
function announce(text) { const el = $('sr-announce'); if (el) el.textContent = text; }
const areaPath = (suffix, aoi = state.aoi) => `${BASE}/${encodeURIComponent(aoi.name)}/${suffix}`;

function svgIcon(d, { size = 16, stroke = 'currentColor', width = 2, fill = 'none', dash } = {}) {
  const svg = document.createElementNS(SVGNS, 'svg');
  for (const [k, v] of Object.entries({ width: size, height: size, viewBox: '0 0 24 24', fill, stroke, 'stroke-width': width, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true' })) svg.setAttribute(k, String(v));
  if (dash) svg.setAttribute('stroke-dasharray', dash);
  const path = document.createElementNS(SVGNS, 'path'); path.setAttribute('d', d); svg.append(path);
  return svg;
}
function moveIcon(name, color) {
  const svg = document.createElementNS(SVGNS, 'svg');
  for (const [k, v] of Object.entries({ width: 22, height: 12, viewBox: '0 0 22 12', 'aria-hidden': 'true' })) svg.setAttribute(k, v);
  const path = document.createElementNS(SVGNS, 'path');
  for (const [k, v] of Object.entries({ d: MOVE_INFO[name]?.icon || 'M2 6 H20', fill: 'none', stroke: color, 'stroke-width': 1.8, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' })) path.setAttribute(k, v);
  svg.append(path); return svg;
}
const safeColor = c => /^#[\da-f]{3,8}$/i.test(c) ? c : '#4C566A';
function trackParts(track) {
  const m = /^(\d+)([AD])_(\d+)$/.exec(track || '');
  return m ? { track: m[1], dir: m[2] === 'A' ? 'ASC' : 'DESC', frame: m[3] } : null;
}
function trackLine(aoi) {
  const t = trackParts(aoi?.track);
  return t ? `TRK ${t.track} · ${t.dir} · FRM ${t.frame} · 12-DAY` : `TRACK ${aoi?.track || 'UNKNOWN'}`;
}

/* ---------------- status, banners, toast ---------------- */
function linkStatus(kind, text) { $('app-status').dataset.state = kind; $('app-status-text').textContent = text; }
// Banners stack in #banner-stack; offset the map/panels by its measured height rather than a
// fixed per-banner constant, since net/demo/sample banners can be visible at the same time.
function syncBannerOffset() { body.style.setProperty('--banner-offset', `${$('banner-stack').offsetHeight}px`); }
// Banner text can wrap or reflow (resize, font load) without any banner being shown/hidden; observe the container itself.
if (typeof ResizeObserver === 'function') new ResizeObserver(syncBannerOffset).observe($('banner-stack'));
function netError(message) {
  $('net-banner').hidden = !message; $('net-detail').textContent = message || '';
  if (message) linkStatus('error', 'OFFLINE');
  syncBannerOffset();
}
function toast(kind, message, actions = [], key = null) {
  if (key && key === state.toastKey) return;
  state.toastKey = key; clearTimeout(state.toastTimer);
  const el = $('map-toast');
  const color = kind === 'warn' ? '#D08770' : '#D8DEE9';
  const icon = svgIcon(kind === 'warn' ? ICON.warn : 'M12 11v6M12 7.5h.01', { stroke: color });
  if (kind !== 'warn') { const c = document.createElementNS(SVGNS, 'circle'); c.setAttribute('cx', 12); c.setAttribute('cy', 12); c.setAttribute('r', 9); icon.prepend(c); }
  const row = actions.length ? h('div', { class: 'row-gap' }, actions.map(([label, fn, primary]) => h('button', { type: 'button', class: `btn${primary ? ' btn-p' : ''}`, onclick: () => { hideToast(); fn(); } }, label))) : null;
  el.replaceChildren(icon, h('div', { style: 'flex:1' }, h('div', {}, message), row));
  el.hidden = false;
  state.toastTimer = setTimeout(hideToast, actions.length ? 9000 : 6000);
}
function hideToast() { $('map-toast').hidden = true; state.toastKey = null; }

/* ---------------- tabs & help ---------------- */
function showTab(name) {
  document.querySelectorAll('[data-screen]').forEach(el => { el.hidden = el.dataset.screen !== name; });
  document.querySelectorAll('.tabs [role="tab"]').forEach(el => el.setAttribute('aria-selected', String(el.dataset.tab === name)));
  body.dataset.screenActive = name;
  if (name !== 'dance') pause();
  else requestAnimationFrame(() => { state.map?.resize(); state.compareMap?.resize(); });
}
document.querySelectorAll('.tabs [role="tab"]').forEach((el, i, tabs) => {
  el.addEventListener('click', () => showTab(el.dataset.tab));
  el.addEventListener('keydown', event => {
    if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
    event.preventDefault(); const next = tabs[(i + (event.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
    next.focus(); showTab(next.dataset.tab);
  });
});
$('help').addEventListener('click', () => {
  const open = $('help-pop').hidden; $('help-pop').hidden = !open; $('help').setAttribute('aria-expanded', String(open));
});

/* ---------------- layers & legend ---------------- */
// Prefer the capability-driven GET /api/nisar/{aoi}/availability catalogue (per-layer reason,
// independent of whether a summary exists yet) over guessing from state.summary alone; that
// heuristic is only a fallback for the moment before availability has loaded for this AOI.
function layerAvailability(key) {
  const info = state.availability?.layers?.[key];
  if (info) {
    const available = info.per_date ? (info.dates || []).length > 0 : info.available === true;
    return { available, reason: info.reason || null };
  }
  const available = !!state.layers[key] && (!DERIVED.has(key) || !!state.summary);
  return { available, reason: available ? null : 'Available after this area finishes processing' };
}
const layerAvailable = key => layerAvailability(key).available;
function layerSwatch(key) {
  const stops = (state.layers[key]?.stops || []).map(s => safeColor(s[1]));
  if (!stops.length) return '#4C566A';
  if (state.layers[key]?.units === 'dB') return `linear-gradient(90deg, ${stops.join(', ')})`;
  if (stops.length === 1) return stops[0];
  const step = 100 / stops.length;
  return `linear-gradient(90deg, ${stops.map((c, i) => `${c} ${i * step}% ${(i + 1) * step}%`).join(', ')})`;
}
function layerUnit(key) {
  const info = state.layers[key]; if (!info) return '';
  if (!layerAvailable(key) || (PASS_LAYERS.includes(key) && state.na.has(`${key}|${state.date}`))) return 'N/A';
  if (info.units) return info.units;
  return key === 'change' ? 'Δ dB' : key === 'moves' ? 'class' : 'mask';
}
function renderLayerLists() {
  for (const [id, keys] of [['pass-layers', PASS_LAYERS], ['period-layers', PERIOD_LAYERS]]) {
    $(id).replaceChildren(...keys.filter(k => state.layers[k]).map(key => {
      const sw = h('span', { class: 'sw' }); sw.style.background = layerSwatch(key);
      const { available, reason } = layerAvailability(key);
      return h('button', { type: 'button', class: 'row-btn', 'aria-pressed': String(state.layer === key), disabled: !available,
        title: available ? (state.layers[key].explain || '') : (reason || 'Available after this area finishes processing'), onclick: () => setLayer(key) },
        sw, h('span', { class: 't' }, state.layers[key].title || key), h('span', { class: 'u' }, layerUnit(key)));
    }));
  }
  $('m-layer-sw').style.background = layerSwatch(state.layer);
  $('m-layer-code').textContent = CODES[state.layer] || state.layer.toUpperCase();
  $('m-layer').setAttribute('aria-label', `Map layer: ${state.layers[state.layer]?.title || state.layer}. Open layers`);
}
function legendBody(key, compact = false) {
  const info = state.layers[key]; if (!info) return [];
  const stops = info.stops || [];
  const out = [];
  if (info.units === 'dB' && stops.length >= 2) {
    const [lo, hi] = state.ranges[state.aoi?.name]?.[key] || [stops[0][0], stops.at(-1)[0]];
    const grad = h('div', { class: 'grad' }); grad.style.background = layerSwatch(key);
    const ticks = [0, 1, 2, 3].map(i => Math.round(lo + (hi - lo) * i / 3));
    out.push(h('div', {}, grad, h('div', { class: 'ticks mono' }, ticks.map((t, i) => h('span', {}, i === 3 ? `${t} dB` : `${t}`))),
      compact ? null : h('div', { class: 'legend-ends' }, h('span', {}, stops[0][2] || 'low'), h('span', {}, stops.at(-1)[2] || 'high'))));
  } else if (key === 'moves') {
    out.push(h('div', { class: 'legend-grid' }, stops.map(([, color, label]) => h('div', {}, moveIcon(label, safeColor(color)), label))));
  } else if (key === 'change') {
    // The change layer is one date pair (availability.layers.change), not the whole record.
    const range = `CHANGE · ${periodLabel('change')}`;
    out.push(h('div', { class: 'legend-rows' }, stops.map(([, color, label]) => {
      const sw = h('span', { class: 'chip-sw' }); sw.style.background = safeColor(color);
      return h('div', {}, sw, `${/bright/i.test(label) ? '▲ Got ' : /dark/i.test(label) ? '▼ Got ' : ''}${label}`);
    }), h('div', { class: 'mono fine warn' }, range)));
  } else {
    out.push(h('div', { class: 'legend-rows' }, stops.map(([, color, label]) => {
      const sw = h('span', { class: 'chip-sw' }); sw.style.background = safeColor(color);
      return h('div', {}, sw, `${label} on this pass`);
    }), compact ? null : h('div', { class: 'dim' }, h('span', { class: 'chip-sw empty' }), 'Not detected · transparent')));
  }
  return out;
}
function driverLegend() {
  // Persistent reference for the colored outlines drawn on the map (events-fill/events-line in eventLayers()):
  // previously the only way to learn an outline's meaning was a floating text label repeated over every
  // region (removed - see updateRegionLabels()) or clicking each one individually. One color key here covers
  // every outline on the map regardless of which base layer or date is selected.
  return [
    h('div', { class: 'row-between' }, h('span', { class: 'eyebrow' }, 'Change outline colors'), h('span', { class: 'mono fine' }, 'driver')),
    h('div', { class: 'legend-rows' }, Object.entries(DRIVERS).map(([label, color]) => {
      const sw = h('span', { class: 'chip-sw' }); sw.style.background = color;
      if (label === 'uncertain') sw.style.cssText += 'background:none;border:1.5px dashed ' + color;
      return h('div', {}, sw, titleCase(label));
    })),
  ];
}
function renderLegend() {
  const key = state.layer, info = state.layers[key];
  if (!info) { $('legend').replaceChildren(...driverLegend()); return; }
  const more = h('details', {}, h('summary', {}, (() => { const s = svgIcon('M12 11v6M12 7.5h.01', { size: 14 }); const c = document.createElementNS(SVGNS, 'circle'); c.setAttribute('cx', 12); c.setAttribute('cy', 12); c.setAttribute('r', 9); s.prepend(c); return s; })(), 'What does this mean?'),
    h('p', {}, info.explain || 'No description available.'));
  $('legend').replaceChildren(
    h('div', { class: 'row-between' }, h('span', { class: 'eyebrow' }, `Legend · ${info.title || key}`), h('span', { class: 'mono fine' }, layerUnit(key))),
    ...legendBody(key), more, h('hr', { class: 'legend-sep' }), ...driverLegend());
}
function setLayer(key) {
  if (!layerAvailable(key)) return;
  state.layer = key;
  // Change outlines draw the whole-period aggregate event overlay, colored by driver - and the "flooding"
  // driver's color is literally the same blue as the water-mask layer itself. Leaving outlines on by
  // default while looking at a per-date layer (hh/hv/water/fv) visually merges the two and buries the real
  // per-date change (verified: with outlines on, two dates 56% apart in water area looked identical; with
  // outlines off, the real difference in the river channel became clearly visible). Outlines ARE the point
  // when looking at change/moves (they're already the aggregate), so default them on only there.
  state.outlines = PERIOD_LAYERS.includes(key);
  toggleEvents(); renderLayerLists(); renderLegend(); refreshMaps(); renderHud(); renderLimits();
  if (state.comparing) renderCompare();
}

/* ---------------- timeline ---------------- */
const allGaps = () => timelineGaps(state.dates, [...state.modeGaps, ...(state.summary?.gaps || [])]);
function trackPct(date) {
  const first = dayNum(state.dates[0]), last = dayNum(state.dates.at(-1));
  return last === first ? 50 : Math.max(0, Math.min(100, 100 * (dayNum(date) - first) / (last - first)));
}
function renderTimeline() {
  const track = $('date-track'), dates = state.dates;
  const few = dates.length < 2;
  const warming = state.preloading && readyCount() < 2;
  $('play').disabled = few || warming; $('prev').disabled = few; $('next').disabled = few; $('compare-open').disabled = few; $('m-compare').disabled = few;
  const reason = dates.length ? 'Play and Compare need at least two passes' : 'No passes ingested yet';
  for (const id of ['play', 'compare-open', 'm-compare']) $(id).title = few ? reason : '';
  if (!few && warming) $('play').title = 'Play unlocks when two passes have loaded';
  if (!dates.length) {
    track.replaceChildren(h('div', { class: 'tl-empty' }, state.aoi ? 'No passes ingested for this area yet.' : 'Loading passes…'));
    $('pass-no').textContent = ''; $('selected-date').textContent = 'No dates loaded'; $('pass-water').textContent = '';
    return;
  }
  const first = dayNum(dates[0]), last = dayNum(dates.at(-1));
  const nodes = [];
  // month labels at real month starts
  const start = new Date(first * 86400000), end = new Date(last * 86400000);
  for (let d = new Date(Date.UTC(start.getUTCFullYear(), start.getUTCMonth() + (start.getUTCDate() > 1 ? 1 : 0), 1)); d <= end; d.setUTCMonth(d.getUTCMonth() + 1)) {
    const iso = d.toISOString().slice(0, 10);
    const el = h('span', { class: 'tl-month', 'aria-hidden': 'true' }, fmtShort(iso).slice(3)); el.style.left = `${trackPct(iso)}%`;
    if (trackPct(iso) < 92) nodes.push(el);
  }
  // measured water silhouette (only when a summary exists)
  const water = waterEntries(state.summary);
  if (water.length > 1 && last > first) {
    const max = Math.max(...water.map(([, v]) => v)) || 1;
    const svg = document.createElementNS(SVGNS, 'svg');
    for (const [k, v] of Object.entries({ class: 'tl-spark', viewBox: '0 0 1000 40', preserveAspectRatio: 'none', 'aria-hidden': 'true' })) svg.setAttribute(k, v);
    const gaps = allGaps(); const runs = [[]];
    water.forEach(([d, v], i) => {
      if (i > 0 && gaps.some(([a, b]) => dayNum(a) < dayNum(d) && dayNum(b) > dayNum(water[i - 1][0]))) runs.push([]);
      runs.at(-1).push([trackPct(d) * 10, 40 - v / max * 38]);
    });
    for (const run of runs.filter(r => r.length > 1)) {
      const p = document.createElementNS(SVGNS, 'path');
      p.setAttribute('d', `M${run[0][0]},40 L${run.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' L')} L${run.at(-1)[0]},40 Z`);
      p.setAttribute('fill', '#5E81AC'); p.setAttribute('fill-opacity', '.28'); svg.append(p);
    }
    nodes.push(svg);
  }
  for (const [a, b, why] of allGaps()) {
    if (dayNum(b) < first || dayNum(a) > last) continue;
    const l = trackPct(a), r = trackPct(b);
    const gap = h('div', { class: 'tl-gap hatch', tabindex: '0', role: 'img', 'aria-label': `No usable data from ${fmtDate(a)} to ${fmtDate(b)}: ${why}`, title: `No usable data ${a} → ${b}: ${why}` });
    gap.style.left = `${l}%`; gap.style.width = `${Math.max(0.5, r - l)}%`; nodes.push(gap);
    const label = h('span', { class: 'tl-gap-label', 'aria-hidden': 'true' }, `NO DATA · ${why}`); label.style.left = `${(l + r) / 2}%`; nodes.push(label);
  }
  nodes.push(h('div', { class: 'tl-base' }));
  dates.forEach((date, i) => {
    const tick = h('button', { type: 'button', class: `date-tick${state.preloading && !state.loaded.has(date) ? ' pending' : ''}`, 'data-date': date, 'aria-label': `Pass ${i + 1}, ${fmtDate(date)}`, title: fmtDate(date), onclick: () => { pause(); selectDate(date); } }, h('span', {}));
    tick.style.left = `${trackPct(date)}%`; nodes.push(tick);
  });
  nodes.push(h('div', { class: 'tl-head', id: 'tl-head', 'aria-hidden': 'true' }), h('div', { class: 'tl-diamond', id: 'tl-diamond', 'aria-hidden': 'true' }));
  const firstLbl = h('span', { class: 'tl-foot' }, fmtDate(dates[0])); firstLbl.style.left = '0';
  const mid = h('span', { class: 'tl-foot mid' }, `${dates.length} PASS${dates.length === 1 ? '' : 'ES'} · SPACED BY REAL TIME`); mid.style.left = '50%'; mid.style.transform = 'translateX(-50%)';
  const lastLbl = h('span', { class: 'tl-foot' }, fmtDate(dates.at(-1))); lastLbl.style.right = '0';
  nodes.push(firstLbl, mid, lastLbl);
  if (dates.length === 1) nodes.push(h('div', { class: 'tl-note mono' }, `Only one pass so far. Next pass expected around ${fmtShort(nextPassEstimate(dates[0]))} (estimate, 12-day repeat).`));
  track.replaceChildren(...nodes);
  updateTimelineMarks();
}
/** Date range to shade: the compared dates, or the open evidence card's two-pass window. */
function windowRange() {
  if (state.comparing && state.date && state.compareDate) return [state.date, state.compareDate].sort();
  const p = state.view === 'evidence' ? state.regions[state.selected]?.feature.properties : null;
  return p && state.dates.includes(p.date_a) && state.dates.includes(p.date_b) ? [p.date_a, p.date_b].sort() : null;
}
function updateTimelineMarks() {
  const i = state.dates.indexOf(state.date);
  document.querySelectorAll('.date-tick').forEach((el, k) => {
    const d = el.dataset.date, isL = state.comparing && d === state.date, isR = state.comparing && d === state.compareDate && !isL;
    el.classList.toggle('active', k === i); el.classList.toggle('past', k < i);
    el.classList.toggle('cmp', isR);
    el.classList.toggle('pending', state.preloading && !state.loaded.has(d));
    el.setAttribute('aria-current', k === i ? 'date' : 'false');
    const mark = isL ? 'L' : isR ? 'R' : '';
    let lbl = el.querySelector('.tick-lbl');
    if (mark && !lbl) { lbl = h('span', { class: 'tick-lbl mono', 'aria-hidden': 'true' }); el.append(lbl); }
    if (lbl) { if (mark) { lbl.textContent = mark; lbl.dataset.side = mark; } else lbl.remove(); }
  });
  if ($('tl-head') && state.date) { $('tl-head').style.left = `${trackPct(state.date)}%`; $('tl-diamond').style.left = `${trackPct(state.date)}%`; }
  const range = windowRange();
  let win = $('tl-window');
  if (range && !win && $('tl-head')) { win = h('div', { class: 'tl-window', id: 'tl-window' }); $('tl-head').before(win); }
  if (win && !range) win.remove();
  if (win && range) { win.style.left = `${trackPct(range[0])}%`; win.style.width = `${trackPct(range[1]) - trackPct(range[0])}%`; win.title = state.comparing ? '' : 'Evidence window: the two passes this region was measured between'; }
  $('pass-no').textContent = i >= 0 ? `Pass ${i + 1} of ${state.dates.length} · UTC` : '';
  $('selected-date').textContent = state.date ? fmtDate(state.date) : 'No dates loaded';
  const w = state.summary?.water_km2?.[state.date];
  $('pass-water').textContent = state.comparing && state.compareDate ? `L ${fmtShort(state.date)} · R ${fmtShort(state.compareDate)}`
    : isNum(w) ? `water ${fmt(w)} km² est.` : state.summary ? 'water — no estimate' : 'raw radar · findings pending';
}
function selectDate(date) {
  if (!state.dates.includes(date)) return;
  hideToast(); // a stale "no data on <old date>" toast must not linger describing a date the user already left
  state.date = date;
  updateTimelineMarks(); renderHud(); renderLayerLists(); refreshMaps(); updateWaterMarker(); renderMobilePeak();
  if (state.series) renderChart($('series-chart'), state.series, { highlightDate: date, gaps: allGaps() });
  if (state.comparing) renderCompare();
}
function step(delta) {
  if (state.dates.length < 2) return;
  const i = state.dates.indexOf(state.date);
  selectDate(state.dates[(i + delta + state.dates.length) % state.dates.length]);
}
// While playing, the live regions that change every step (#selected-date, #dashboard) are switched off so a
// screen reader isn't flooded; on pause one summary line is announced instead.
function setLive(on) { for (const id of ['selected-date', 'dashboard']) $(id).setAttribute('aria-live', on ? 'polite' : 'off'); }
function pause() {
  const wasPlaying = !!state.timer;
  clearInterval(state.timer); state.timer = null; body.classList.remove('playing');
  $('play').setAttribute('aria-label', 'Play through passes'); $('hud-rec').classList.remove('on');
  setLive(true);
  if (wasPlaying && state.date) {
    const i = state.dates.indexOf(state.date), w = state.summary?.water_km2?.[state.date];
    announce(`Paused on ${fmtDate(state.date)}, pass ${i + 1} of ${state.dates.length}${isNum(w) ? `, estimated open water ${fmt(w)} square kilometres` : ''}.`);
  }
}
function play() {
  if (state.timer) { pause(); return; }
  if (state.dates.length < 2 || (state.preloading && readyCount() < 2)) return;
  setLive(false);
  body.classList.add('playing'); $('play').setAttribute('aria-label', 'Pause'); $('hud-rec').classList.add('on');
  state.timer = setInterval(() => step(1), PLAY_STEP_MS / state.speed);
}
$('play').addEventListener('click', play);
$('prev').addEventListener('click', () => { pause(); step(-1); });
$('next').addEventListener('click', () => { pause(); step(1); });
$('speed').addEventListener('click', () => {
  const speeds = [1, 2, 0.5]; state.speed = speeds[(speeds.indexOf(state.speed) + 1) % speeds.length];
  const label = state.speed === 0.5 ? '½×' : `${state.speed}×`;
  $('speed').textContent = label; $('speed').setAttribute('aria-label', `Playback speed ${state.speed}x`);
  if (state.timer) { pause(); play(); }
});

{
  // Drag the playhead: always snaps to the nearest real pass (never between passes, never into an outage gap).
  const track = $('date-track'); let dragging = false;
  const snapAt = e => {
    const rect = track.getBoundingClientRect(); if (!rect.width) return;
    const date = snapToPass(state.dates, allGaps(), (e.clientX - rect.left) / rect.width * 100);
    if (date && date !== state.date) selectDate(date);
  };
  let down = null; // capture only once the pointer actually moves, so a plain click still reaches its .date-tick
  track.addEventListener('pointerdown', e => { if (e.button === 0 && state.dates.length > 1) down = { x: e.clientX, id: e.pointerId }; });
  track.addEventListener('pointermove', e => {
    if (!down || e.pointerId !== down.id) return;
    if (!dragging) {
      if (Math.abs(e.clientX - down.x) < 4) return;
      dragging = true; pause(); track.setPointerCapture(e.pointerId);
    }
    snapAt(e);
  });
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) track.addEventListener(type, () => { dragging = false; down = null; });
}

/* ---------------- HUD ---------------- */
function renderHud() {
  const t = trackParts(state.aoi?.track);
  const prov = provenance();
  const source = prov === 'real' ? 'NISAR · L-SAR' : prov === 'synthetic' ? 'DEMO · SYNTHETIC' : 'SOURCE UNVERIFIED';
  $('hud-code').textContent = `${source} · ${CODES[state.layer] || ''}${t ? ` · TRK ${t.track} ${t.dir}` : ''}`;
  $('hud-date').textContent = AGGREGATE.has(state.layer) ? periodLabel(state.layer) : state.date || '—';
}
function updateScale() {
  if (!state.map) return;
  const lat = state.map.getCenter().lat, zoom = state.map.getZoom();
  const mpp = 40075016.686 * Math.cos(lat * Math.PI / 180) / (512 * 2 ** zoom);
  const s = niceScale(mpp, 96);
  $('hud-scale-bar').style.width = `${s.px}px`; $('hud-scale-label').textContent = s.label;
}
const lonLat = (lng, lat) => `${Math.abs(lat).toFixed(4)}°${lat >= 0 ? 'N' : 'S'}  ${Math.abs(lng).toFixed(4)}°${lng >= 0 ? 'E' : 'W'}`;

/* ---------------- per-date loading progress ---------------- */
const readyCount = () => state.dates.filter(d => state.loaded.has(d)).length;
function renderLoading() {
  const el = $('map-loading'), total = state.dates.length, n = readyCount();
  if (!state.preloading || !total) { el.hidden = true; return; }
  el.hidden = false;
  $('map-loading-text').textContent = `${n} OF ${total} · ${titleCase(state.aoi.name).toUpperCase()}`;
  el.querySelector('.bar span').style.cssText = `width:${Math.round(100 * n / total)}%;animation:none;transform:none`;
}
function tileXY(url, aoi = state.aoi) {
  const bbox = aoi?.bbox; if (!Array.isArray(bbox) || !state.map) return null;
  // use the camera fitArea is animating to, not the in-flight one
  let c = state.map.getCenter(), zoom = state.map.getZoom();
  try { const cam = state.map.cameraForBounds([[bbox[0], bbox[1]], [bbox[2], bbox[3]]], { padding: fitPadding() }); if (cam) { c = cam.center; zoom = cam.zoom; } } catch { /* keep current camera */ }
  const c2 = maplibregl.LngLat.convert(c);
  const inside = c2.lng >= bbox[0] && c2.lng <= bbox[2] && c2.lat >= bbox[1] && c2.lat <= bbox[3];
  const lon = inside ? c2.lng : (bbox[0] + bbox[2]) / 2, lat = inside ? c2.lat : (bbox[1] + bbox[3]) / 2;
  const z = Math.max(6, Math.min(16, Math.round(zoom))), n = 2 ** z, r = lat * Math.PI / 180;
  const x = Math.floor((lon + 180) / 360 * n), y = Math.floor((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * n);
  return url.replace('{z}', z).replace('{x}', x).replace('{y}', y);
}
/** Warm each pass in turn (one tile per date, 3 at a time). A date counts as loaded when its request settles; failures never block play. */
async function preloadDates() {
  const generation = state.generation, aoi = state.aoi, layer = PASS_LAYERS.includes(state.layer) && layerAvailable(state.layer) ? state.layer : 'hh';
  const queue = [...state.dates];
  state.loaded = new Set(); state.preloading = queue.length > 1;
  $('map-loading').hidden = true;
  if (!state.preloading) return;
  renderLoading(); renderTimeline();
  const worker = async () => {
    while (queue.length && generation === state.generation) {
      const date = queue.shift(), url = tileXY(tileUrl(layer, date, aoi), aoi);
      if (url) { try { await fetch(url); } catch { /* counted as settled */ } }
      if (generation !== state.generation) return;
      state.loaded.add(date); renderLoading(); updateTimelineMarks();
      if (readyCount() === 2) renderTimeline();
    }
  };
  await Promise.all([worker(), worker(), worker()]);
  if (generation !== state.generation) return;
  state.preloading = false; $('map-loading').hidden = true; renderTimeline();
}

/* ---------------- maps ---------------- */
// Deliberately no external basemap (no network dependency, no API key, fully self-contained) - but a flat
// void outside the data looked broken when zoomed out, so a small locally-vendored world outline (Natural
// Earth 110m, simplified+rounded to ~140KB, same-origin fetch, no third-party tile service) gives geographic
// context, muted so the selected AOI's own bbox (drawn separately, bright) stands out against it.
function baseStyle() {
  return {
    version: 8,
    sources: {
      'world-outline': { type: 'geojson', data: 'vendor/world-outline.geojson' },
      'aoi-bbox': { type: 'geojson', data: { type: 'FeatureCollection', features: [] } },
    },
    layers: [
      { id: 'background', type: 'background', paint: { 'background-color': '#242933' } },
      // Previously #2E3440 fill on a #242933 background: only ~10 RGB units apart, confirmed by pixel-
      // sampling to render correctly but be imperceptible at a glance - bumped to an actually visible
      // contrast while staying muted (clearly not data, unlike the bright accent colors the radar/events
      // layers use).
      { id: 'world-fill', type: 'fill', source: 'world-outline', paint: { 'fill-color': '#3B4252' } },
      { id: 'world-line', type: 'line', source: 'world-outline', paint: { 'line-color': '#4C566A', 'line-width': 0.9 } },
      { id: 'aoi-bbox-fill', type: 'fill', source: 'aoi-bbox', paint: { 'fill-color': '#88C0D0', 'fill-opacity': 0.06 } },
      { id: 'aoi-bbox-line', type: 'line', source: 'aoi-bbox', paint: { 'line-color': '#88C0D0', 'line-width': 1.6, 'line-dasharray': [2, 1.5] } },
    ],
  };
}
function updateAoiBboxLayer(map) {
  const bbox = state.aoi?.bbox;
  const valid = Array.isArray(bbox) && bbox.length === 4 && bbox.every(Number.isFinite);
  const features = valid ? [{ type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [[
    [bbox[0], bbox[1]], [bbox[2], bbox[1]], [bbox[2], bbox[3]], [bbox[0], bbox[3]], [bbox[0], bbox[1]],
  ]] } }] : [];
  map.getSource('aoi-bbox')?.setData({ type: 'FeatureCollection', features });
}
/** Attribution follows provenance: the NISAR / ASF credit is only shown once the dataset is confirmed real. */
function updateAttribution() {
  if (!state.map) return;
  if (state.attribution) state.map.removeControl(state.attribution);
  const prov = provenance();
  const text = prov === 'real' ? 'NISAR · NASA / ISRO · ASF DAAC' : prov === 'synthetic' ? 'Synthetic demo data · not NASA/ISRO observations' : 'Data source unverified';
  state.attribution = new maplibregl.AttributionControl({ compact: true, customAttribution: text });
  state.map.addControl(state.attribution, 'bottom-left');
}
async function initMaps() {
  if (!window.maplibregl) throw new Error('The vendored map library did not load.');
  if (typeof maplibregl.supported === 'function' && !maplibregl.supported()) throw new Error('WebGL is unavailable. Enable hardware acceleration to view the radar map.');
  state.map = new maplibregl.Map({ container: 'dance-map', style: baseStyle(), center: [84.2, 27.3], zoom: 7, attributionControl: false });
  state.compareMap = new maplibregl.Map({ container: 'compare-map', style: baseStyle(), center: [84.2, 27.3], zoom: 7, interactive: false, attributionControl: false });
  state.map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'bottom-right');
  updateAttribution();
  state.map.on('move', () => {
    state.compareMap.jumpTo({ center: state.map.getCenter(), zoom: state.map.getZoom(), bearing: state.map.getBearing(), pitch: state.map.getPitch() });
    updateScale();
  });
  state.map.on('mousemove', e => { $('hud-cursor').textContent = `${lonLat(e.lngLat.lng, e.lngLat.lat)} · CURSOR`; });
  state.map.on('mouseout', () => { $('hud-cursor').textContent = ''; });
  // MapLibre ignores 404 tiles silently; availability is probed in probeLayer(). Other tile failures surface here.
  for (const map of [state.map, state.compareMap]) map.on('error', event => {
    if (!String(event.sourceId).startsWith('radar') || event.error?.status === 404) return;
    toast('warn', `Map tiles could not load: ${event.error?.message || 'unknown error'}`, [], 'tile-error');
  });
  state.map.on('click', event => {
    if (!state.aoi) return;
    if (state.cpOn && state.map.getLayer('cp-pin')) { // a click on a check-point pin selects it (the box itself stays clickable for spot charts)
      const pin = state.map.queryRenderedFeatures(event.point, { layers: ['cp-pin'] })[0];
      if (pin) { selectCheckpoint(String(pin.properties?.id)); return; }
    }
    const ids = ['events-fill', 'events-line', 'events-uncertain'].filter(id => state.map.getLayer(id));
    let feature = state.outlines && ids.length ? state.map.queryRenderedFeatures(event.point, { layers: ids })[0] : null;
    let pos = feature ? state.regions.findIndex(r => r.idx === Number(feature.properties?._idx)) : -1;
    // On the HH change layer the coloured pixels belong to regions too small/uncertain to outline by default:
    // a click there still opens that region's evidence instead of only the spot chart.
    if (pos < 0 && state.layer === 'change') {
      pos = regionAt(state.regions, event.lngLat.lng, event.lngLat.lat);
      if (pos >= 0) feature = state.regions[pos].feature;
    }
    if (feature && pos >= 0) { closeSpot(); showRegion(pos); return; } // the evidence panel has its own region timeline
    loadSpot(event.lngLat.lng, event.lngLat.lat, feature);
  });
  await Promise.all([state.map, state.compareMap].map(map => new Promise(resolve => map.once('load', resolve))));
  state.ready = true; updateScale(); refreshMaps(); eventLayers(); updateAoiBboxLayer(state.map); drawCheckpoints(); fitArea();
}
function fitPadding() {
  return matchMedia('(max-width: 760px)').matches ? { top: 70, bottom: 200, left: 20, right: 70 } : { top: 40, bottom: 170, left: (body.classList.contains('panels-collapsed') ? 84 : 352), right: 392 };
}
function fitArea() {
  const bbox = state.aoi?.bbox;
  if (state.ready) updateAoiBboxLayer(state.map);
  if (state.ready && Array.isArray(bbox) && bbox.length === 4 && bbox.every(Number.isFinite)) {
    const padding = fitPadding();
    state.map.fitBounds([[bbox[0], bbox[1]], [bbox[2], bbox[3]]], { padding, duration: ms(650) });
  }
}
function tileUrl(layer, date, aoi = state.aoi) {
  return `${areaPath('tiles', aoi)}/${encodeURIComponent(layer)}/${encodeURIComponent(date)}/{z}/{x}/{y}.png`;
}
/** Remove every raster layer/source except `keep` (used once the new date has painted, so dates cross-fade instead of blinking). */
function retireRadar(map, keep = null) {
  const kept = id => keep && (id === keep || id === `${keep}-base`);
  for (const layer of map.getStyle().layers.filter(l => l.id.startsWith('radar-') && !kept(l.id))) map.removeLayer(layer.id);
  for (const id of Object.keys(map.getStyle().sources).filter(id => id.startsWith('radar-') && !kept(id))) map.removeSource(id);
}
function raster(map, layer, date) {
  if (!map) return;
  const url = state.aoi && date && layer && layerAvailable(layer) ? tileUrl(layer, date) : null;
  if (map.__radarUrl === url) return;
  map.__radarUrl = url;
  if (!url) { retireRadar(map); if (map === state.map) hideNaOverlay(); return; }
  if (map === state.map) hideNaOverlay();
  probeLayer(map === state.map ? 'left' : 'right', layer, date, url);
  const id = `radar-${++state.radarSeq}`;
  map.addSource(id, { type: 'raster', tiles: [url], tileSize: 256, minzoom: 6, maxzoom: 16 });
  const hasOld = map.getStyle().layers.some(l => l.id.startsWith('radar-'));
  const before = map.getLayer('events-fill') ? 'events-fill' : undefined;
  if (DERIVED.has(layer) && layerAvailable('hh')) {
    const baseDate = AGGREGATE.has(layer) ? (state.ranges[state.aoi?.name]?.base_date || state.summary?.dates?.find(validDate) || date) : date;
    map.addSource(`${id}-base`, { type: 'raster', tiles: [tileUrl('hh', baseDate)], tileSize: 256, minzoom: 6, maxzoom: 16 });
    map.addLayer({ id: `${id}-base`, type: 'raster', source: `${id}-base`, paint: { 'raster-opacity': HH_UNDERLAY_OPACITY, 'raster-fade-duration': hasOld ? ms(FADE_MS) : 0 } }, before);
  }
  map.addLayer({ id, type: 'raster', source: id, paint: { 'raster-opacity': 1, 'raster-fade-duration': hasOld ? ms(FADE_MS) : 0 } }, before);
  const done = () => { if (map.__radarUrl === url && map.getLayer(id)) retireRadar(map, id); };
  if (map === state.map) {
    if (!state.preloading) { $('map-loading').hidden = false; $('map-loading-text').textContent = `${state.dates.length} PASSES · ${titleCase(state.aoi.name).toUpperCase()}`; }
    map.once('idle', () => { if (!state.preloading) $('map-loading').hidden = true; done(); });
  } else map.once('idle', done);
  let tries = 0; // safety net if 'idle' never fires: only retire once the new source has loaded, else re-arm a few times
  const safety = () => { if (map.getSource(id) && !map.isSourceLoaded(id) && tries++ < 4) setTimeout(safety, 1000); else done(); };
  setTimeout(safety, ms(FADE_MS) + 1500);
}
function hideNaOverlay() { $('map-na').hidden = true; }
/** Request one tile inside the AOI; a 404 means this layer has no file for this pass (shown, never borrowed from another date). */
async function probeLayer(side, layer, date, url) {
  const aoi = state.aoi, generation = state.generation, bbox = aoi?.bbox;
  if (!Array.isArray(bbox)) return;
  let status;
  const probeUrl = tileXY(url, aoi); if (!probeUrl) return;
  try { status = (await fetch(probeUrl)).status; } catch { return; }
  const current = side === 'left' ? state.layer === layer && (AGGREGATE.has(layer) || state.date === date)
    : state.comparing && state.compareLayer === layer && (AGGREGATE.has(layer) || state.compareDate === date);
  if (status !== 404 || generation !== state.generation || !current) return;
  if (side === 'left') {
    if (!AGGREGATE.has(layer)) { state.na.add(`${layer}|${date}`); renderLayerLists(); }
    $('map-na').hidden = false;
    $('map-na-text').textContent = `${CODES[layer] || layer} N/A · ${AGGREGATE.has(layer) ? periodLabel(layer) : fmtShort(date)}`;
  }
  const name = state.layers[layer]?.title || layer;
  const actions = layer !== 'hh' && state.layers.hh ? [['Show HH', () => (side === 'left' ? setLayer('hh') : setCompare({ layer: 'hh' })), true]] : [];
  const next = !AGGREGATE.has(layer) && side === 'left' ? state.dates.find(d => d > date) : null;
  if (next) actions.push([`Next pass → ${fmtShort(next)}`, () => selectDate(next)]);
  toast('info', AGGREGATE.has(layer) ? `${name} is not available for this area yet.` : `No ${name} on ${fmtShort(date)}. That pass has no file for this layer yet.`, actions, `${side}|${layer}|${date}`);
}
function eventLayers() {
  const map = state.map; if (!state.ready) return;
  if (map.getSource('events')) { map.getSource('events').setData(state.events); }
  else {
    map.addSource('events', { type: 'geojson', data: state.events });
    const driver = ['coalesce', ['get', 'driver', ['get', 'explanation']], 'uncertain'];
    const named = Object.keys(DRIVERS).filter(k => k !== 'uncertain');
    const match = ['match', driver, ...named.flatMap(k => [k, DRIVERS[k]]), DRIVERS.uncertain];
    const known = ['in', driver, ['literal', named]];
    // Real SAR speckle produces thousands of tiny detections at/near MIN_EVENT_PX (90% of Gandak's 22,400
    // events are under 0.1 km^2) - drawing a fill for every one of them visually saturates the whole AOI in
    // overlapping color, burying the actual per-date layer underneath and making any two dates look the
    // same regardless of real change. SIGNIFICANT filters the default map display to the real signal (still
    // ~2% of events, a few hundred); nothing is discarded from the data - full counts stay in the Findings
    // panel and regions list, this only changes what's drawn on the map by default.
    const significant = ['>=', ['coalesce', ['get', 'area_km2'], 0], SIGNIFICANT_AREA_KM2];
    map.addLayer({ id: 'events-fill', type: 'fill', source: 'events', filter: ['all', known, significant], paint: { 'fill-color': match, 'fill-opacity': 0.14 } });
    map.addLayer({ id: 'events-line', type: 'line', source: 'events', filter: ['all', known, significant], paint: { 'line-color': match, 'line-width': 2 } });
    map.addLayer({ id: 'events-uncertain', type: 'line', source: 'events', filter: ['all', ['!', known], significant], paint: { 'line-color': DRIVERS.uncertain, 'line-width': 1.6, 'line-dasharray': [2.5, 2] } });
    map.addLayer({ id: 'events-selected', type: 'line', source: 'events', filter: ['==', ['get', '_idx'], -1], paint: { 'line-color': '#88C0D0', 'line-width': 3 } });
  }
  toggleEvents(); highlightRegion();
}
function highlightRegion() {
  if (!state.ready || !state.map.getLayer('events-selected')) return;
  const r = state.regions[state.selected];
  state.map.setFilter('events-selected', ['==', ['get', '_idx'], r ? r.idx : -1]);
}
function updateRegionLabels() {
  state.labels.forEach(m => m.remove()); state.labels = [];
  // Previously drew a floating text box ("FLOODED VEGETATION", "BIOMASS LOSS", ...) over up to 30 regions -
  // with hundreds of real speckle-driven regions, these piled up into unreadable overlapping text. The
  // colored outline (events-fill/events-line, by driver colour) already carries this on the map; the
  // driver-to-colour mapping now lives once, persistently, in the legend panel (driverLegend()) instead of
  // being repeated as a label over every single region.
}
function toggleEvents() {
  const significant = state.regions.filter(r => (r.feature.properties?.area_km2 || 0) >= SIGNIFICANT_AREA_KM2);
  const hideUncertain = significant.some(r => driverOf(r.feature) !== 'uncertain');
  for (const id of ['events-fill', 'events-line', 'events-uncertain', 'events-selected']) {
    const on = state.outlines && !(id === 'events-uncertain' && hideUncertain);
    if (state.ready && state.map.getLayer(id)) state.map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');
  }
  const none = !state.regions.length, why = 'No candidate change regions for this area';
  for (const id of ['show-events', 'm-outlines', 'rail-outlines']) {
    const el = $(id); el.setAttribute('aria-pressed', String(state.outlines && !none)); el.disabled = none;
    if (none) el.title = why; else el.removeAttribute('title');
  }
  const shown = hideUncertain ? significant.filter(r => driverOf(r.feature) !== 'uncertain').length : significant.length;
  $('outlines-note').textContent = none ? why
    : shown < state.regions.length ? `${fmt(shown, 0)} of ${fmt(state.regions.length, 0)} shown · ≥${SIGNIFICANT_AREA_KM2} km²${hideUncertain ? ', clear cause' : ''}`
    : '';
  $('outlines-note').title = none || shown >= state.regions.length ? ''
    : `Only regions of at least ${SIGNIFICANT_AREA_KM2} km²${hideUncertain ? ' with an identified cause' : ''} are outlined; most of the rest are speckle-sized. On the HH change layer, click any coloured pixel to open its region.`;
  updateRegionLabels();
}
function setOutlines(on) { state.outlines = on; toggleEvents(); }
function refreshMaps() {
  if (!state.ready) return;
  raster(state.map, state.layer, AGGREGATE.has(state.layer) ? (state.dates[0] || state.date) : state.date);
  if (state.comparing) raster(state.compareMap, state.compareLayer, AGGREGATE.has(state.compareLayer) ? (state.dates[0] || state.compareDate) : state.compareDate);
}

/* ---------------- compare / swipe ---------------- */
function sideLabel(layer, date) { return `${CODES[layer] || layer} · ${AGGREGATE.has(layer) ? periodLabel(layer) : fmtDate(date)}`; }
function setSwipe(value) {
  state.swipe = Math.max(0, Math.min(100, value));
  $('map-stage').style.setProperty('--swipe', `${state.swipe}%`);
  $('compare-map').style.clipPath = `inset(0 0 0 ${state.swipe}%)`;
  const handle = $('swipe-handle');
  handle.setAttribute('aria-valuenow', String(Math.round(state.swipe)));
  handle.setAttribute('aria-valuetext', `${Math.round(state.swipe)} percent, left ${sideLabel(state.layer, state.date)}, right ${sideLabel(state.compareLayer, state.compareDate)}`);
}
function setCompare({ layer, date } = {}) {
  if (layer && state.layers[layer] && layerAvailable(layer)) state.compareLayer = layer;
  if (date && state.dates.includes(date)) state.compareDate = date;
  renderCompare(); refreshMaps();
}
function toggleCompare(on, opts = {}) {
  if (on && state.dates.length < 2) return;
  if (on) closeSpot();
  state.comparing = on; body.classList.toggle('comparing', on);
  for (const id of ['compare-map', 'swipe', 'compare-card', 'compare-card-left', 'between']) $(id).hidden = !on;
  $('compare-open').setAttribute('aria-pressed', String(on)); $('m-compare').setAttribute('aria-pressed', String(on));
  if (on) {
    setCompareCompact(isMobile()); // phones: start compact so the card doesn't sit on the swipe handle
    if (opts.left) selectDate(opts.left);
    const i = state.dates.indexOf(state.date);
    state.compareDate = opts.right && state.dates.includes(opts.right) ? opts.right
      : state.compareDate && state.compareDate !== state.date && state.dates.includes(state.compareDate) ? state.compareDate
      : state.dates[i + 1] ?? state.dates[i - 1];
    state.compareLayer = opts.layer || (layerAvailable('water') && state.layer !== 'water' ? 'water' : state.layer);
    if (!layerAvailable(state.compareLayer)) state.compareLayer = 'hh';
    setSwipe(state.swipe); renderCompare(); refreshMaps();
    requestAnimationFrame(() => state.compareMap?.resize());
  } else {
    if (state.ready && state.compareMap) { state.compareMap.__radarUrl = null; retireRadar(state.compareMap); }
  }
  renderTimeline();
}
function renderCompare() {
  if (!state.comparing) return;
  const sel = $('compare-layer');
  sel.replaceChildren(...[...PASS_LAYERS, ...PERIOD_LAYERS].filter(k => state.layers[k]).map(k =>
    h('option', { value: k, disabled: !layerAvailable(k) }, `${state.layers[k].title || k} · ${layerUnit(k)}`)));
  sel.value = state.compareLayer;
  $('compare-legend').replaceChildren(...legendBody(state.compareLayer, true));
  $('compare-dates').replaceChildren(...compareChips(state.dates, allGaps()).map(chip => chip.gap
    ? h('button', { type: 'button', class: 'date-chip gap hatch', disabled: true, 'aria-label': `No data ${fmtShort(chip.from)} to ${fmtShort(chip.to)}: ${chip.reason}`, title: `${chip.reason} (${fmtShort(chip.from)} → ${fmtShort(chip.to)})` }, 'no data')
    : h('button', {
      type: 'button', class: `date-chip${chip.date === state.date ? ' left' : ''}`, 'aria-pressed': String(chip.date === state.compareDate),
      'aria-label': `Right side ${fmtDate(chip.date)}${chip.date === state.date ? ' (left side date)' : ''}`, onclick: () => setCompare({ date: chip.date }),
    }, fmtShort(chip.date))));
  // left card mirrors the right one: layer, legend, date and pass number
  const leftIdx = state.dates.indexOf(state.date), rightIdx = state.dates.indexOf(state.compareDate);
  $('compare-left-layer').textContent = `${state.layers[state.layer]?.title || state.layer} · ${layerUnit(state.layer)}`;
  $('compare-left-legend').replaceChildren(...legendBody(state.layer, true));
  $('compare-left-date').textContent = AGGREGATE.has(state.layer) ? periodLabel(state.layer) : `${fmtShort(state.date)}${leftIdx >= 0 ? ` · PASS ${leftIdx + 1}` : ''}`;
  $('compare-date-text').textContent = AGGREGATE.has(state.compareLayer) ? periodLabel(state.compareLayer) : `${fmtShort(state.compareDate)}${rightIdx >= 0 ? ` · PASS ${rightIdx + 1}` : ''}`;
  $('map-label').replaceChildren(h('span', { class: 'c8' }, '◀ L'), sideLabel(state.layer, state.date));
  $('compare-label').replaceChildren(sideLabel(state.compareLayer, state.compareDate), h('span', { class: 'c9' }, 'R ▶'));
  // between readout
  const [a, b] = [state.date, state.compareDate].sort();
  const days = a && b ? daysBetween(a, b) : 0;
  const wa = state.summary?.water_km2?.[a], wb = state.summary?.water_km2?.[b];
  const parts = [h('div', { class: 'col' }, h('span', { class: 'eyebrow' }, 'Between passes'), h('span', { class: 'mono' }, days ? `${fmtShort(a)} → ${fmtShort(b)} · ${days} days` : `${fmtShort(a)} · same pass`))];
  if (isNum(wa) && isNum(wb)) parts.push(h('div', { class: 'sep' }), h('div', { class: 'col' }, h('span', { class: 'fine', style: 'font-size:12px' }, 'Open water'), h('span', { class: 'mono', style: 'font-size:15px;font-weight:600' }, `${fmt(wa)} → ${fmt(wb)} km²`)), h('span', { class: 'badge b-est' }, 'Estimate'));
  const caveat = days ? `Any change happened some time inside this ${days}-day window, not on a single day.` : '';
  const spans = days && pairSpansGap(a, b, allGaps());
  if (days) parts.push(h('div', { class: 'sep' }), h('span', { class: 'note' }, caveat));
  if (spans) parts.push(h('span', { class: 'badge b-est', title: 'A data gap falls between these two passes' }, '⚠ spans data gap'));
  $('between').replaceChildren(...parts);
  // The .between strip is hidden on phones, so the same caveat lives inside the right-hand card too.
  $('compare-window-note').replaceChildren(...(days ? [h('span', {}, `${fmtShort(a)} → ${fmtShort(b)} · ${days} days. ${caveat}`), spans ? h('span', { class: 'gap-warn' }, '⚠ This window spans a data gap.') : null] : []));
  setSwipe(state.swipe); updateTimelineMarks();
}
function setCompareCompact(on) {
  state.compareCompact = on; $('compare-card').classList.toggle('compact', on);
  const btn = $('compare-collapse'); btn.setAttribute('aria-expanded', String(!on));
  btn.setAttribute('aria-label', on ? 'Show comparison options' : 'Hide comparison options'); btn.textContent = on ? 'Options ▾' : 'Hide ▴';
}
$('compare-collapse').addEventListener('click', () => setCompareCompact(!state.compareCompact));
$('compare-open').addEventListener('click', () => toggleCompare(!state.comparing));
$('m-compare').addEventListener('click', () => toggleCompare(!state.comparing));
$('compare-close').addEventListener('click', () => toggleCompare(false));
$('compare-close-left').addEventListener('click', () => toggleCompare(false));
$('compare-layer').addEventListener('change', () => setCompare({ layer: $('compare-layer').value }));
$('compare-swap').addEventListener('click', () => {
  if (!layerAvailable(state.compareLayer)) return;
  const [leftLayer, leftDate, rightDate] = [state.layer, state.date, state.compareDate];
  state.layer = state.compareLayer; state.compareLayer = leftLayer; state.compareDate = leftDate;
  renderLayerLists(); renderLegend(); renderHud();
  selectDate(rightDate); renderCompare(); refreshMaps();
});
{
  const handle = $('swipe-handle');
  handle.addEventListener('pointerdown', e => { e.preventDefault(); handle.setPointerCapture(e.pointerId); });
  handle.addEventListener('pointermove', e => {
    if (!handle.hasPointerCapture(e.pointerId)) return;
    const rect = $('map-stage').getBoundingClientRect();
    setSwipe((e.clientX - rect.left) / rect.width * 100);
  });
  handle.addEventListener('keydown', e => {
    const delta = swipeDelta(e.key);
    if (delta != null) { e.preventDefault(); setSwipe(state.swipe + delta); }
    else if (e.key === 'Home') { e.preventDefault(); setSwipe(0); }
    else if (e.key === 'End') { e.preventDefault(); setSwipe(100); }
  });
}

/* ---------------- findings ---------------- */
function setView(view) {
  state.view = view;
  $('findings-view').hidden = view !== 'findings'; $('regions-view').hidden = view !== 'regions'; $('evidence-view').hidden = view !== 'evidence';
  if (view === 'findings' && body.dataset.sheet === 'regions') setSheet('findings', false);
  if (view !== 'findings' && body.dataset.sheet !== 'regions') setSheet('regions', false);
  updateTimelineMarks();
}
document.querySelectorAll('[data-back]').forEach(el => el.addEventListener('click', () => { state.selected = -1; highlightRegion(); setView('findings'); }));
/** Collapsible section whose open/closed state survives the frequent panel re-renders. */
function fold(id, title, body, hint) {
  const el = h('details', { class: 'fold', open: state.folds.has(id) },
    h('summary', {}, h('span', { class: 'card-title' }, title), hint ? h('span', { class: 'mono fine' }, hint) : null), body);
  el.addEventListener('toggle', () => { if (el.open) state.folds.add(id); else state.folds.delete(id); });
  return el;
}
function tile(k, v, s, opts = {}) {
  const el = h(opts.onclick ? 'button' : 'div', { class: `tile${opts.pending ? ' pending' : ''}`, type: opts.onclick ? 'button' : null, onclick: opts.onclick || null },
    h('div', { class: 'k' }, k), h('div', { class: 'v' }, v), s ? h('div', { class: 's' }, s) : null);
  return el;
}
function monthsRow(first, last) {
  const row = h('div', { class: 'mono', style: 'position:relative;height:14px;margin-top:2px;margin-left:7.3%;font-size:10px;color:var(--n4)' });
  const f = dayNum(first), l = dayNum(last); if (!(l > f)) return row;
  const start = new Date(f * 86400000);
  for (let d = new Date(Date.UTC(start.getUTCFullYear(), start.getUTCMonth() + (start.getUTCDate() > 1 ? 1 : 0), 1)); dayNum(d.toISOString().slice(0, 10)) <= l; d.setUTCMonth(d.getUTCMonth() + 1)) {
    const iso = d.toISOString().slice(0, 10), pct = (dayNum(iso) - f) / (l - f) * 92.7;
    if (pct > 88) break;
    const s = h('span', { style: 'position:absolute' }, fmtShort(iso).slice(3)); s.style.left = `${pct}%`; row.append(s);
  }
  return row;
}
function renderDashboard() {
  const panel = $('dashboard'), s = state.summary, aoi = state.aoi;
  $('findings-title').textContent = aoi ? `Findings · ${titleCase(aoi.name)}` : 'Findings';
  if (!aoi) { panel.replaceChildren(h('p', { class: 'status-line' }, 'No study area selected.')); return; }
  if (!s) {
    if (!state.dates.length) {
      panel.replaceChildren(h('div', { class: 'empty-state' }, h('strong', {}, 'No passes yet'), h('p', {}, 'No radar observations have been ingested for this area. Nothing is measured, so nothing is shown.')));
      return;
    }
    const text = state.summaryStatus === 'loading' ? 'Loading findings…' : state.summaryStatus === 'error' ? 'Findings could not be loaded.' : 'Findings still processing.';
    const detail = state.summaryStatus === 'error' ? ` ${state.summaryError || ''}` : ' Raw radar images work now. We hide numbers until they’re ready.';
    panel.replaceChildren(
      h('div', { class: 'processing' }, h('strong', {}, text), h('span', { class: 'dim' }, detail),
        state.summaryStatus === 'loading' ? null : h('div', {}, h('button', { type: 'button', class: 'btn', onclick: refreshCatalog }, svgIcon(ICON.refresh, { size: 13 }), 'Re-check'))),
      h('div', { class: 'tiles' }, tile('Peak open water', '—', '', { pending: true }), tile('Regions', '—', '', { pending: true })),
      h('div', { class: 'tiles' }, tile('Passes ingested', String(state.dates.length), `${fmtShort(state.dates[0])} → ${fmtShort(state.dates.at(-1))}`)));
    return;
  }
  const nodes = [];
  const peak = peakWater(s);
  if (peak) {
    nodes.push(h('div', {}, h('div', { class: 'peak-label' }, 'Peak open water'),
      h('div', { class: 'peak' }, h('span', { class: 'num' }, fmt(peak.value, peak.value >= 100 ? 0 : 1)), h('span', { class: 'unit' }, 'km²'), h('span', { class: 'badge b-est', style: 'margin-left:4px' }, 'Estimate')),
      h('div', { class: 'peak-sub' }, 'on ', h('span', { class: 'mono' }, fmtDate(peak.date)),
        peak.ratio ? [' · ', h('span', { class: 'mono' }, `${peak.ratio.toFixed(1)}×`), ` the ${fmtShort(peak.first)} level`] : null)));
    const svg = document.createElementNS(SVGNS, 'svg');
    svg.setAttribute('id', 'water-chart'); svg.setAttribute('width', '100%'); svg.setAttribute('height', '96'); svg.style.display = 'block'; svg.style.marginTop = '4px';
    const entries = waterEntries(s);
    svg.setAttribute('aria-label', `Estimated open water per pass, peaking at ${fmt(peak.value)} square kilometres on ${fmtDate(peak.date)}`);
    nodes.push(h('div', { class: 'card-in' }, h('div', { class: 'row-between' }, h('span', { class: 'card-title' }, 'Water area per pass'), h('span', { class: 'mono fine' }, 'km² · est.')), svg, monthsRow(entries[0][0], entries.at(-1)[0])));
    renderWaterChart(svg, entries, { gaps: allGaps(), currentDate: state.date });
  } else nodes.push(h('p', { class: 'status-line' }, 'Water estimates unavailable for this area.'));

  const gaps = allGaps().filter(([a, b]) => dayNum(b) >= dayNum(state.dates[0] || a) && dayNum(a) <= dayNum(state.dates.at(-1) || b));
  const longest = gaps.reduce((m, [a, b]) => Math.max(m, daysBetween(a, b)), 0);
  const unc = state.regions.filter(r => !isKnownDriver(driverOf(r.feature))).length;
  const evSub = state.eventsStatus === 'ok' ? (unc ? `${fmt(unc, 0)} uncertain` : 'none uncertain') : state.eventsStatus === 'loading' ? 'loading outlines' : 'outlines unavailable';
  const fv = Object.entries(s.fv_km2 || {}).filter(([, v]) => isNum(v));
  const fvPeak = fv.length ? fv.reduce((m, e) => e[1] > m[1] ? e : m) : null;
  nodes.push(h('div', { class: `tiles${fvPeak ? ' tiles-3' : ''}` },
    tile('Change regions', isNum(s.n_events) ? fmt(s.n_events, 0) : '—', evSub, { onclick: () => setView('regions') }),
    tile('Passes', String(state.dates.length), gaps.length ? `${gaps.length} gap${gaps.length > 1 ? 's' : ''} · ${longest} d` : 'no gaps'),
    fvPeak ? tile('Flooded veg.', `${fmt(fvPeak[1], 0)} km²`, `peak ${fmtShort(fvPeak[0])} · est.`) : null));

  nodes.push(synthesisCard());

  if (s.narrative) nodes.push(fold('narrative', 'Full written summary', h('p', { class: 'narrative-text' }, s.narrative)));

  const stops = state.layers.moves?.stops || [];
  const colorOf = name => safeColor(stops.find(st => st[2] === name)?.[1] || '#4C566A');
  const moves = Object.entries(s.moves_pct || {}).filter(([, v]) => isNum(v) && v > 0);
  if (moves.length) {
    const bar = h('div', { class: 'stack-bar', role: 'img', 'aria-label': moves.map(([k, v]) => `${k} ${fmt(v)} percent`).join(', ') });
    for (const [k, v] of moves) { const seg = h('span', {}); seg.style.width = `${v}%`; seg.style.background = colorOf(k); bar.append(seg); }
    const top = moves.reduce((m, e) => e[1] > m[1] ? e : m);
    nodes.push(fold('moves', 'Yearly move · share of area', h('div', {}, bar, h('div', { class: 'move-rows' }, moves.map(([k, v]) => h('div', { class: 'move-row' }, moveIcon(k, colorOf(k)), h('span', { class: 'name' }, k), h('span', { class: 'hint' }, MOVE_INFO[k]?.hint || ''), h('span', { class: 'mono' }, `${fmt(v)}%`))))),
      `${fmt(top[1], 0)}% ${top[0]}`));
  } else nodes.push(fold('moves', 'Yearly move · share of area', h('p', { class: 'status-line' }, 'Pattern classification unavailable, or no pixels were classified.'), 'n/a'));

  const changes = (s.changes || []).filter(c => validDate(c.date_a) && validDate(c.date_b));
  if (changes.length) {
    const max = Math.max(1e-9, ...changes.flatMap(c => [c.inc_km2, c.dec_km2].filter(isNum)));
    const bar = (v, color) => { const sp = h('span', {}); sp.style.width = `${isNum(v) ? v / max * 80 : 0}%`; sp.style.background = color; return sp; };
    nodes.push(fold('changes', 'Change between passes', h('div', {},
      h('div', { class: 'intervals' }, changes.map(c => {
        const spans = c.spans_gap === true || pairSpansGap(c.date_a, c.date_b, allGaps());
        return h('div', { class: 'interval' },
          h('span', { class: 'mono', style: 'font-size:11px' }, `${fmtShort(c.date_a)}→${fmtShort(c.date_b)}`, spans ? h('span', { class: 'gap-warn', title: typeof c.reason === 'string' && c.reason ? c.reason : 'A data gap falls between these two passes' }, ' ⚠ spans data gap') : null),
          h('div', { class: 'bars' }, h('div', {}, bar(c.inc_km2, '#D08770'), `▲ ${fmt(c.inc_km2)}`), h('div', {}, bar(c.dec_km2, '#5E81AC'), `▼ ${fmt(c.dec_km2)}`)));
      })),
      h('p', { class: 'fine', style: 'margin-top:8px;font-size:11.5px' }, '▲ got brighter · ▼ got darker (km², est.). Brightness changes, not confirmed flood areas.')),
      `${changes.length} intervals`));
  }
  if (s.reason) nodes.push(fold('reason', 'Data limitations', h('p', { class: 'status-line' }, s.reason), 'read'));
  if (state.eventsStatus === 'ok') nodes.push(h('a', { class: 'btn', href: areaPath('events.geojson'), download: `${aoi.name}-events.geojson`, onclick: savedConfirm }, svgIcon(ICON.download, { size: 15 }), 'Download regions · GeoJSON'));
  panel.replaceChildren(...nodes);
}
/** After a GeoJSON download starts, show "Saved · N regions" for a few seconds, then restore the button. */
function savedConfirm(event) {
  const btn = event.currentTarget; if (btn.dataset.saved) return;
  const original = [...btn.childNodes]; btn.dataset.saved = '1'; btn.classList.add('saved');
  btn.replaceChildren(svgIcon(ICON.check, { size: 15, width: 2.6 }), `Saved · ${state.regions.length} region${state.regions.length === 1 ? '' : 's'}`);
  setTimeout(() => { btn.replaceChildren(...original); btn.classList.remove('saved'); delete btn.dataset.saved; }, 4000);
}
function updateWaterMarker() {
  const svg = $('water-chart');
  if (svg && state.summary) renderWaterChart(svg, waterEntries(state.summary), { gaps: allGaps(), currentDate: state.date });
}
function driverName(driver) { return driver === 'uncertain' ? 'uncertain' : isKnownDriver(driver) ? driver : `${driver} (unknown driver)`; }
function driverChip(driver) {
  const unc = !isKnownDriver(driver);
  const chip = h('span', { class: `driver-chip${unc ? ' unc' : ''}` }, h('span', { class: 'mk' }), driver === 'uncertain' ? 'Uncertain ?' : unc ? `${driver} · unknown driver ?` : driver);
  if (!unc) { chip.style.borderColor = DRIVERS[driver] || '#D8DEE9'; chip.style.background = `${DRIVERS[driver] || '#D8DEE9'}38`; chip.firstChild.style.background = DRIVERS[driver] || '#D8DEE9'; }
  else chip.style.borderColor = '#D8DEE9';
  return chip;
}
/** An event's date pair spans a data gap: flagged by the API (spans_gap) or visible in the known gaps. */
const spansGapOf = p => p?.spans_gap === true || pairSpansGap(p?.date_a, p?.date_b, allGaps());
function renderRegions() {
  const bodyEl = $('regions-body');
  $('sheet-regions-tab').textContent = state.regions.length ? `Regions · ${state.regions.length}` : 'Regions';
  if (state.eventsStatus === 'loading') { bodyEl.replaceChildren(h('p', { class: 'status-line' }, 'Loading change regions…')); return; }
  if (state.eventsStatus !== 'ok') {
    bodyEl.replaceChildren(h('div', { class: 'empty-state' }, h('strong', {}, 'Change regions unavailable'),
      h('p', {}, state.summary ? (state.eventsError || 'This area has no change-region file yet.') : 'Regions appear after this area finishes processing.')));
    return;
  }
  if (!state.regions.length) {
    const f = state.dates[0], l = state.dates.at(-1);
    bodyEl.replaceChildren(h('div', { class: 'empty-state' }, svgIcon('M5 6l7-3 7 4-1 10-8 4-6-6z', { size: 40, stroke: '#D8DEE9', width: 1.6, dash: '3 2' }),
      h('strong', {}, 'No candidate changes found'),
      h('p', {}, `Between ${fmtShort(f)} and ${fmtShort(l)}, nothing passed our change checks. That is a result, not an error.`),
      layerAvailable('moves') ? h('button', { type: 'button', class: 'btn', onclick: () => { setLayer('moves'); setView('findings'); } }, 'See yearly move instead') : null));
    return;
  }
  bodyEl.replaceChildren(h('p', { class: 'fine', style: 'font-size:11.5px;line-height:1.5' }, 'Colours identify proposed drivers, not confirmed causes. Dashed means uncertain.'),
    h('div', { class: 'region-list' }, state.regions.map((r, pos) => {
      const d = driverOf(r.feature), p = r.feature.properties || {};
      const known = isKnownDriver(d);
      const mk = h('span', { class: `mk${known ? '' : ' unc'}` }); if (known) mk.style.background = DRIVERS[d];
      return h('button', { type: 'button', class: 'region-item', onclick: () => showRegion(pos, true) }, mk,
        h('span', { class: 'nm' }, driverName(d)), h('span', { class: 'mono fine' }, `${r.id} · ${fmt(p.area_km2)} km²${spansGapOf(p) ? ' · ⚠ gap' : ''}`));
    })));
}
function showRegion(pos, fly = false) {
  const r = state.regions[pos]; if (!r) return;
  state.selected = pos; highlightRegion();
  const p = r.feature.properties || {}, e = explanationOf(r.feature), d = driverOf(r.feature), unc = !isKnownDriver(d);
  $('ev-index').textContent = `REGION ${r.id} · ${pos + 1} / ${state.regions.length}`;
  $('ev-prev').disabled = state.regions.length < 2; $('ev-next').disabled = state.regions.length < 2;
  const conf = isNum(e.confidence) ? Math.max(0, Math.min(1, e.confidence)) : null;
  const segs = confidenceSegments(conf);
  const meter = h('div', { class: 'meter', role: 'meter', 'aria-label': 'Heuristic confidence', 'aria-valuemin': 0, 'aria-valuemax': 1, 'aria-valuenow': conf ?? 0,
    'aria-valuetext': conf == null ? 'unavailable' : `${conf.toFixed(2)}, heuristic, not a probability` }, [0, 1, 2, 3, 4].map(i => h('span', { class: i < (segs || 0) ? 'on' : '' })));
  const days = validDate(p.date_a) && validDate(p.date_b) ? daysBetween(p.date_a, p.date_b) : null;
  const dir = p.direction === 'increase' ? 'brighter' : p.direction === 'decrease' ? 'darker' : null;
  const because = asList(e.because), cant = asList(e.cant_tell); // string or list, both accepted
  const gapWarn = spansGapOf(p);
  const fact = (k, v, sub) => h('div', {}, h('div', { class: 'k' }, k), h('div', { class: 'v' }, v), sub);
  $('event-detail').replaceChildren(
    h('div', {}, h('div', { class: 'row-gap' }, driverChip(d), h('span', { class: 'mono fine' }, 'PROPOSED DRIVER')),
      h('h2', { class: 'ev-title' }, unc ? 'No single cause fits these numbers' : (e.mechanism || 'No physical mechanism has been established.')),
      h('p', { class: 'ev-sub' }, dir ? `This region got ${dir} in HH between the two passes.${unc ? ' The radar change is measured; its cause is uncertain.' : ''}` : 'Direction of change not recorded.'),
      gapWarn ? h('p', { class: 'gap-warn', style: 'margin-top:6px' }, `⚠ Spans a data gap${typeof p.reason === 'string' && p.reason ? `: ${p.reason}` : ''}. The change may have happened any time in a longer window than one revisit.`) : null),
    h('div', { id: 'ev-story', class: 'ev-story', 'aria-live': 'polite' }, h('div', { class: 'ev-story-h' }, `How ${r.id} unfolded`),
      h('p', { class: 'status-line' }, `Reading ${r.id} across every analysed pass…`)),
    h('div', { class: 'facts' },
      fact('Between passes', `${fmtShort(p.date_a)} → ${fmtShort(p.date_b)}`, days != null ? h('div', { class: 's' }, `${days}-DAY WINDOW`) : null),
      fact('Area', `${fmt(p.area_km2)} km²`, h('div', { style: 'margin-top:4px' }, h('span', { class: 'badge b-est', style: 'height:17px;font-size:9px' }, 'Estimate'))),
      fact('HH change', signed(p.d_hh), h('div', { class: 's' }, `MEAN${isNum(p.d_hh) ? ` · ${p.d_hh < 0 ? 'DARKER' : 'BRIGHTER'}` : ''}`)),
      fact('HV change', signed(p.d_hv), h('div', { class: 's' }, `MEAN${isNum(p.d_hv) ? ` · ${p.d_hv < 0 ? 'DARKER' : 'BRIGHTER'}` : ''}`))),
    h('div', {}, h('div', { class: 'row-between' }, h('span', { style: 'font-size:13px;font-weight:500' }, 'Confidence'), h('span', { class: 'badge b-est' }, 'Heuristic')),
      h('div', { class: 'row-gap', style: 'margin-top:8px;flex-wrap:nowrap;gap:10px' }, meter, h('span', { class: 'mono', style: 'font-size:12px' }, conf == null ? 'n/a' : conf.toFixed(2))),
      h('div', { class: 'fine', style: 'font-size:11.5px;margin-top:6px' }, unc || !conf ? 'No rule gave a clear answer, so no confidence is claimed.' : 'A rule-based score from the explainer’s checks. Not a probability.')),
    h('div', {}, h('div', { style: 'font-size:13px;font-weight:500;margin-bottom:8px' }, 'Because…'),
      because.length ? h('div', { style: 'display:flex;flex-direction:column;gap:8px' }, because.map(b => h('div', { class: 'li' }, svgIcon(ICON.check, { stroke: '#88C0D0', width: 2.4 }),
        h('span', {}, b, ' ', h('span', { class: 'mono', style: 'font-size:10px;color:var(--n8)' }, `· ${measuredTag()}`)))))
        : h('p', { class: 'status-line' }, 'No measured evidence favours a single cause.')),
    h('div', { class: 'cant' }, h('div', { class: 'cant-h' }, svgIcon(ICON.warn, { stroke: '#D08770' }), 'What radar can’t tell us'),
      h('ul', {}, (cant.length ? cant : ['The cause of a brightness change cannot be confirmed from radar brightness alone.']).map(c => h('li', {}, c)))),
    h('div', { class: 'ev-actions' },
      h('button', { type: 'button', class: 'btn btn-p', disabled: !(state.dates.includes(p.date_a) && state.dates.includes(p.date_b)),
        onclick: () => toggleCompare(true, { left: p.date_a, right: p.date_b, layer: 'hh' }) }, svgIcon('M3 4h18v16H3z M12 2v20', { size: 15 }), 'Compare dates'),
      h('a', { class: 'btn', href: areaPath('events.geojson'), download: `${state.aoi.name}-events.geojson`, onclick: savedConfirm }, svgIcon(ICON.download, { size: 15 }), 'GeoJSON')));
  setView('evidence'); openSheet();
  if (fly && state.ready && isNum(p.cx) && isNum(p.cy)) state.map.easeTo({ center: [p.cx, p.cy], duration: ms(500) });
  loadRegionStory(pos, r.idx, r.id);
}
const SYNTH_COLORS = { flood_pulse: '#5E81AC', lasting_water: '#8FBCBB', temporary: '#EBCB8B', lasting: '#BF616A', recent: '#4C566A' };
/** "Area synthesis": every significant region's full-season timeline added up (GET /{aoi}/synthesis). */
function synthesisCard() {
  const aoi = state.aoi, name = aoi?.name, syn = state.synth[name];
  const head = h('div', { class: 'row-between' }, h('span', { class: 'card-title' }, 'What happened here'),
    h('span', { class: 'mono fine', title: syn?.n_regions != null ? `${syn.n_regions} regions ≥ ${syn.min_area_km2} km², computed at ~${syn.resolution_m} m` : '' }, syn?.n_regions != null ? `${syn.n_regions} REGIONS · ${fmt(syn.area_km2, 0)} KM²` : ''));
  if (syn === undefined) {
    state.synth[name] = null;
    const generation = state.generation;
    getJSON(areaPath('synthesis', aoi)).then(d => { state.synth[name] = d; }, e => { state.synth[name] = { error: e.message }; })
      .then(() => { if (generation === state.generation && state.view === 'findings') renderDashboard(); });
  }
  if (!syn) return h('div', { class: 'card-in synth' }, head, h('p', { class: 'status-line' }, 'Combining every region’s timeline across this area…'));
  if (syn.error) return h('div', { class: 'card-in synth' }, head, h('p', { class: 'status-line' }, `Synthesis unavailable: ${syn.error}`));
  const total = syn.area_km2 || 0;
  const bar = h('div', { class: 'synth-bar', role: 'img', 'aria-label': 'Share of changed area by inferred outcome' },
    (syn.by_inference || []).map(r => { const seg = h('span', { title: `${r.label}: ${fmt(r.area_km2)} km²` }); seg.style.width = `${total ? 100 * r.area_km2 / total : 0}%`; seg.style.background = SYNTH_COLORS[r.key] || '#4C566A'; return seg; }));
  const rows = h('div', { class: 'synth-rows' }, (syn.by_inference || []).map(r => {
    const sw = h('i'); sw.style.background = SYNTH_COLORS[r.key] || '#4C566A';
    return h('div', { title: r.label }, sw, h('span', {}, r.label.split(' (')[0]), h('span', { class: 'mono' }, `${fmt(r.area_km2, 0)} km²`), h('span', { class: 'mono fine' }, `${r.n}`));
  }));
  const q = syn.label_check?.questions, sp = syn.label_check?.supports;
  const check = q && sp && (q.n || sp.n) ? h('p', { class: 'synth-check', title: 'Does each region’s full-season timeline agree with the cause guessed from one pair of passes?' }, 'Full timeline vs label: ',
    h('span', { class: 'v-supports' }, `agrees ${sp.n}`), ' · ', h('span', { class: 'v-questions' }, `disagrees ${q.n}`)) : null;
  const clusters = (syn.clusters || []).filter(c => c.n >= 2).slice(0, 3);
  const clusterList = clusters.length ? h('div', { class: 'synth-clusters' }, h('div', { class: 'mono fine' }, 'CHANGED TOGETHER · CLICK TO SHOW'),
    clusters.map(c => {
      const sw = h('i'); sw.style.background = SYNTH_COLORS[c.category] || '#4C566A';
      const when = c.water_date ? `water ${fmtShort(c.water_date)}${c.drained_by ? ` → drained ${fmtShort(c.drained_by)}` : ', stayed'}` : `${fmtShort(c.date_a)} → ${fmtShort(c.date_b)}`;
      return h('button', { type: 'button', class: 'synth-cluster', onclick: () => showCluster(c) }, sw,
        h('span', {}, h('strong', {}, `${c.n} regions · ${fmt(c.area_km2)} km²`), h('span', { class: 'fine' }, ` ${c.label.split(' (')[0].toLowerCase()} · ${when}${c.landcover ? ` · ${c.landcover.toLowerCase()}` : ''}`)));
    })) : null;
  const statements = (syn.statements || []).filter(x => STORY_KIND[x?.kind] && typeof x.text === 'string').map(x => {
    const [frame, tag, label] = STORY_KIND[x.kind];
    return h('div', { class: `claim ${frame}` }, h('span', { class: tag }, label), h('span', {}, x.text));
  });
  const why = statements.length ? fold('synth-why', 'Reasoning', h('div', { class: 'fold-stack' }, statements), `${statements.length} statements`) : null;
  return h('div', { class: 'card-in synth' }, ...[head, bar, rows, check, clusterList, why].filter(Boolean));
}
function showCluster(c) {
  // a flood cluster reads best as the water mask on the flood date; anything else as the whole-period change layer
  if (c.water_date && state.dates.includes(c.water_date) && layerAvailable('water')) { setLayer('water'); selectDate(c.water_date); }
  else if (layerAvailable('change')) setLayer('change');
  setOutlines(true);
  const pos = state.regions.findIndex(r => r.idx === c.region_idx?.[0]);
  if (pos >= 0) showRegion(pos);
  if (state.ready && state.map.getLayer('events-selected')) state.map.setFilter('events-selected', ['in', ['get', '_idx'], ['literal', c.region_idx || []]]);
  const b = c.bbox;
  if (state.ready && Array.isArray(b) && b.length === 4 && b.every(Number.isFinite)) state.map.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: fitPadding(), duration: ms(650), maxZoom: 13 });
}
const STORY_KIND = { measured: ['c-meas', 'tag c8', '● MEASURED'], reported: ['c-ext', 'tag', '↗ REPORTED'], hypothesis: ['c-hyp', 'tag c15', '? HYPOTHESIS'] };
const claimNode = x => { const [frame, tag, label] = STORY_KIND[x.kind]; return h('div', { class: `claim ${frame}` }, h('span', { class: tag }, label), h('span', {}, x.text)); };
const VERDICT = { supports: 'The timing supports the proposed driver.', questions: 'The timing questions the proposed driver.' };
async function loadRegionStory(pos, idx, rid) {
  const generation = state.generation, aoi = state.aoi;
  let s;
  try { s = await getJSON(areaPath(`regions/${idx}/story`, aoi)); } catch (error) {
    if (generation === state.generation && state.selected === pos && $('ev-story')) $('ev-story').replaceChildren(h('div', { class: 'ev-story-h' }, `How ${rid} unfolded`), h('p', { class: 'status-line' }, `Timeline unavailable: ${error.message}`));
    return;
  }
  if (generation !== state.generation || state.selected !== pos || !$('ev-story')) return;
  const svg = storyChart(s);
  const statements = (Array.isArray(s.statements) ? s.statements : []).filter(x => STORY_KIND[x?.kind] && typeof x.text === 'string');
  const o = s.onset;
  const main = o && validDate(o.date_a) && validDate(o.date_b) && isNum(o.d_hh)
    ? `Main change ${fmtShort(o.date_a)} → ${fmtShort(o.date_b)} · HH ${o.d_hh > 0 ? '+' : '−'}${Math.abs(o.d_hh).toFixed(1)} dB` : null;
  const box = $('ev-story');
  box.replaceChildren(...[
    h('div', { class: 'ev-story-h' }, `How ${rid} unfolded`, h('span', { class: 'mono fine' }, ' · REGION AVERAGE')),
    main ? h('div', { class: 'mono ev-story-main' }, main) : null,
    svg,
    VERDICT[s.consistency] ? h('p', { class: `ev-verdict v-${s.consistency}` }, VERDICT[s.consistency]) : null,
    ...statements.filter(x => x.kind === 'hypothesis').map(claimNode),
    statements.some(x => x.kind !== 'hypothesis') ? fold('story-evidence', 'Measured evidence', h('div', { class: 'fold-stack' }, statements.filter(x => x.kind !== 'hypothesis').map(claimNode)),
      `${statements.filter(x => x.kind !== 'hypothesis').length} facts`) : null,
  ].filter(Boolean));
  box.classList.remove('ev-story-in'); void box.offsetWidth; box.classList.add('ev-story-in');
}
/** Compact region timeline sized for the evidence panel: HH (solid), HV (dashed), open-water share (bars), onset window shaded. */
function storyChart(s) {
  const W = 300, H = 132, L = 30, R = 292, T = 8, B = 104;
  const el = (tag, attrs, text) => { const e = document.createElementNS(SVGNS, tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v)); if (text != null) e.textContent = text; return e; };
  const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, class: 'ev-story-chart', role: 'img', 'aria-label': 'Region-average HH and HV in dB and open-water share per analysed pass' });
  const dates = (s.dates || []).filter(validDate); if (dates.length < 2) return svg;
  const t = dates.map(dayNum), t0 = t[0], t1 = t.at(-1);
  const x = d => L + (dayNum(d) - t0) / Math.max(1, t1 - t0) * (R - L);
  const vals = [...(s.hh || []), ...(s.hv || [])].filter(isNum);
  const lo = Math.floor(Math.min(...vals) / 5) * 5, hi = Math.max(lo + 5, Math.ceil(Math.max(...vals) / 5) * 5);
  const y = v => B - (v - lo) / Math.max(1, hi - lo) * (B - T);
  const txt = { 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9, fill: '#D8DEE9', 'fill-opacity': .75 };
  if (s.onset && validDate(s.onset.date_a) && validDate(s.onset.date_b)) svg.append(el('rect', { x: x(s.onset.date_a), y: T, width: Math.max(2, x(s.onset.date_b) - x(s.onset.date_a)), height: B - T, fill: '#EBCB8B', 'fill-opacity': .12 }));
  (s.water || []).forEach((w, i) => { if (isNum(w) && w > 0) svg.append(el('rect', { x: x(s.dates[i]) - 4, y: B - w * (B - T), width: 8, height: w * (B - T), fill: '#5E81AC', 'fill-opacity': .55 })); });
  for (const v of [lo, hi]) { svg.append(el('line', { x1: L, x2: R, y1: y(v), y2: y(v), stroke: '#4C566A', 'stroke-width': .6 })); svg.append(el('text', { ...txt, x: L - 4, y: y(v) + 3, 'text-anchor': 'end' }, `${v}`)); }
  const line = (arr, color, dash) => {
    const pts = (arr || []).map((v, i) => isNum(v) && validDate(s.dates[i]) ? [x(s.dates[i]), y(v)] : null).filter(Boolean);
    if (pts.length > 1) svg.append(el('polyline', { points: pts.map(p => p.join(',')).join(' '), fill: 'none', stroke: color, 'stroke-width': 1.8, ...(dash ? { 'stroke-dasharray': '4 3' } : {}) }));
    pts.forEach(([px, py]) => svg.append(el('circle', { cx: px, cy: py, r: 2.4, fill: color })));
  };
  line(s.hh, '#88C0D0'); line(s.hv, '#A3BE8C', true);
  [dates[0], dates.at(-1)].forEach((d, i) => svg.append(el('text', { ...txt, x: x(d), y: B + 13, 'text-anchor': i ? 'end' : 'start' }, fmtShort(d))));
  svg.append(el('text', { ...txt, x: L, y: H - 3 }, 'HH ━  HV ┅  dB · bars: water share'));
  return svg;
}
$('ev-prev').addEventListener('click', () => showRegion((state.selected - 1 + state.regions.length) % state.regions.length, true));
$('ev-next').addEventListener('click', () => showRegion((state.selected + 1) % state.regions.length, true));

/* ---------------- spot chart ---------------- */
function placeMarker(lng, lat, bad) {
  if (!state.ready) return;
  if (!state.marker) {
    const el = h('div', { class: 'spot-pin', 'aria-hidden': 'true' }, h('span', { class: 'pin-dot' }), h('span', { class: 'pin-x' }, '×'));
    state.marker = new maplibregl.Marker({ element: el }).setLngLat([lng, lat]).addTo(state.map);
  }
  state.marker.setLngLat([lng, lat]);
  state.marker.getElement().classList.toggle('bad', !!bad); // outside the data: orange × instead of the dot
}
/** Hide the spot card and give the side panel back - but only if loadSpot() was the one that collapsed it. */
function hideSpotPanel() {
  $('spot-panel').hidden = true;
  if (state.spotCollapsed) { state.spotCollapsed = false; setCollapsed(false); }
}
function closeSpot() {
  ++state.pointGeneration; // a response still in flight must not repaint a card the user closed
  state.series = null; state.seriesCp = null; state.spotPending = null;
  state.marker?.remove(); state.marker = null;
  hideSpotPanel(); renderVerdict();
}
$('spot-close').addEventListener('click', closeSpot);
/** opts.cpId: opened from a check point (keeps the side panel open so the check card stays visible, and enables the verdict). */
async function loadSpot(lon, lat, feature, opts = {}) {
  const generation = state.generation, request = ++state.pointGeneration, aoi = state.aoi;
  placeMarker(lon, lat, false);
  const inside = feature ? state.regions.find(r => r.idx === Number(feature.properties?._idx)) : null;
  $('spot-panel').hidden = false; $('spot-csv').hidden = true; $('series-chart').replaceChildren();
  $('spot-status').textContent = `${lonLat(lon, lat)} · loading…`;
  state.series = null; state.seriesCp = null; state.spotPending = opts.cpId || null; renderVerdict();
  if (!isMobile() && !opts.cpId && !body.classList.contains('panels-collapsed')) { setCollapsed(true); state.spotCollapsed = true; }
  try {
    const series = await getJSON(areaPath(`series?lon=${encodeURIComponent(lon)}&lat=${encodeURIComponent(lat)}`, aoi));
    if (generation !== state.generation || request !== state.pointGeneration) return;
    state.series = series; state.seriesCp = opts.cpId || null; state.spotPending = null; renderVerdict();
    renderChart($('series-chart'), series, { highlightDate: state.date, gaps: allGaps() });
    const n = (series.dates || []).length;
    $('spot-status').textContent = `${lonLat(lon, lat)}${inside ? ` · inside ${inside.id}` : ''} · ${n} pass${n === 1 ? '' : 'es'}`;
    $('spot-csv').href = areaPath(`series.csv?lon=${encodeURIComponent(lon)}&lat=${encodeURIComponent(lat)}`, aoi);
    $('spot-csv').setAttribute('download', `${aoi.name}-spot.csv`); $('spot-csv').hidden = false;
  } catch (error) {
    if (generation !== state.generation || request !== state.pointGeneration) return;
    state.spotPending = null;
    const message = spotErrorMessage(error);
    if (error.status === 404) {
      hideSpotPanel(); placeMarker(lon, lat, true); // panel restored on this path too
      toast('warn', message, [], `outside|${lon}|${lat}`);
    } else {
      $('spot-status').textContent = message; // card stays open with the error; closing it restores the panel
    }
    renderVerdict();
  }
}

/* ---------------- flood check points ---------------- */
// Candidate places (from preview images, not from this app's own logic) where the user can look at the
// app's water / change layers and the spot chart to see whether the app finds the same thing.
// Source: aoi.checkpoints (see checkpointsOf() in common.js for the accepted shape).
const CP_NOTE = 'Candidate from preview images — use these views to see whether the app’s own water/change logic finds it. If the spot chart shows the drop but the water/change layers don’t, it’s an app-logic issue; if the chart shows no drop, it’s a data issue.';
const CP_MAP_IDS = ['cp-fill', 'cp-line', 'cp-sel-line', 'cp-pin', 'cp-sel-pin'];
const cpById = id => state.checkpoints.find(c => c.id === id) || null;
function drawCheckpoints() {
  state.cpMarkers.forEach(m => m.remove()); state.cpMarkers = [];
  if (!state.ready) return;
  const map = state.map;
  const boxes = { type: 'FeatureCollection', features: state.checkpoints.map(c => ({ type: 'Feature', properties: { id: c.id }, geometry: { type: 'Polygon', coordinates: [bboxRing(c.bbox)] } })) };
  const pins = { type: 'FeatureCollection', features: state.checkpoints.map(c => ({ type: 'Feature', properties: { id: c.id }, geometry: { type: 'Point', coordinates: c.point } })) };
  if (map.getSource('cp-boxes')) { map.getSource('cp-boxes').setData(boxes); map.getSource('cp-pins').setData(pins); }
  else {
    map.addSource('cp-boxes', { type: 'geojson', data: boxes }); map.addSource('cp-pins', { type: 'geojson', data: pins });
    const none = ['==', ['get', 'id'], ''];
    map.addLayer({ id: 'cp-fill', type: 'fill', source: 'cp-boxes', paint: { 'fill-color': CP_COLOR, 'fill-opacity': 0.07 } });
    map.addLayer({ id: 'cp-line', type: 'line', source: 'cp-boxes', paint: { 'line-color': CP_COLOR, 'line-width': 2, 'line-dasharray': [5, 3] } });
    map.addLayer({ id: 'cp-sel-line', type: 'line', source: 'cp-boxes', filter: none, paint: { 'line-color': '#ECEFF4', 'line-width': 3.5, 'line-dasharray': [5, 3] } });
    map.addLayer({ id: 'cp-pin', type: 'circle', source: 'cp-pins', paint: { 'circle-radius': 6, 'circle-color': CP_COLOR, 'circle-stroke-color': '#ECEFF4', 'circle-stroke-width': 2 } });
    map.addLayer({ id: 'cp-sel-pin', type: 'circle', source: 'cp-pins', filter: none, paint: { 'circle-radius': 11, 'circle-color': 'rgba(0,0,0,0)', 'circle-stroke-color': '#ECEFF4', 'circle-stroke-width': 2.5 } });
  }
  for (const c of state.checkpoints) {
    // Numbered DOM label at the box's north-west corner (like the old per-region labels, but one per check point).
    const el = h('button', { type: 'button', class: 'cp-label mono', 'aria-label': `Check point ${c.rank}: ${c.name}`, onclick: event => { event.stopPropagation(); selectCheckpoint(c.id); } }, String(c.rank));
    state.cpMarkers.push(new maplibregl.Marker({ element: el, anchor: 'bottom-left' }).setLngLat([c.bbox[0], c.bbox[3]]).addTo(map));
  }
  applyCheckpointVisibility(); highlightCheckpoint();
}
function applyCheckpointVisibility() {
  if (state.ready) for (const id of CP_MAP_IDS) if (state.map.getLayer(id)) state.map.setLayoutProperty(id, 'visibility', state.cpOn ? 'visible' : 'none');
  state.cpMarkers.forEach(m => { m.getElement().style.display = state.cpOn ? '' : 'none'; });
  $('cp-switch').setAttribute('aria-pressed', String(state.cpOn));
}
function highlightCheckpoint() {
  const id = state.cpSelected || '';
  if (state.ready) for (const layer of ['cp-sel-line', 'cp-sel-pin']) if (state.map.getLayer(layer)) state.map.setFilter(layer, ['==', ['get', 'id'], id]);
  state.checkpoints.forEach((c, i) => state.cpMarkers[i]?.getElement().classList.toggle('cp-sel', c.id === state.cpSelected));
}
function setCheckpointsOn(on) { state.cpOn = on; applyCheckpointVisibility(); }
$('cp-switch').addEventListener('click', () => setCheckpointsOn(!state.cpOn));
/** Select a check point (null clears): fly to its box (jump when reduced motion is on) and open its check card. */
function selectCheckpoint(id) {
  const c = id == null ? null : cpById(id);
  state.cpSelected = c ? c.id : null;
  if (c && !state.cpOn) setCheckpointsOn(true);
  if (c) { // the card lives in the side panel: make sure it is visible
    if (isMobile()) { setSheet('layers'); openSheet(); } else if (body.classList.contains('panels-collapsed')) { state.spotCollapsed = false; setCollapsed(false); }
  }
  highlightCheckpoint(); renderCheckpoints(); renderVerdict();
  const bounds = c && bboxBounds(c.bbox);
  if (bounds && state.ready) state.map.fitBounds(bounds, { padding: fitPadding(), duration: ms(700), maxZoom: 14 });
  if (c) ($('cp-card').hidden ? $('cp-list').querySelector('[aria-pressed="true"]') : $('cp-card'))?.scrollIntoView({ block: 'nearest', behavior: reducedMotion.matches ? 'auto' : 'smooth' });
}
function renderCheckpoints() {
  const list = state.checkpoints;
  $('cp-section').hidden = !list.length;
  if (!list.length) { $('cp-list').replaceChildren(); $('cp-card').replaceChildren(); $('cp-card').hidden = true; return; }
  $('cp-switch').setAttribute('aria-pressed', String(state.cpOn));
  $('cp-section').append($('cp-card')); // park the card outside the list before the list is rebuilt
  $('cp-list').replaceChildren(...list.map(c => {
    const line = checkpointRealCheckLine(c) || checkpointEvidenceLine(c);
    return h('button', { type: 'button', class: 'cp-item', title: line || null, 'aria-pressed': String(c.id === state.cpSelected), onclick: () => selectCheckpoint(c.id === state.cpSelected ? null : c.id) },
      h('span', { class: 'cp-rank mono' }, String(c.rank)),
      h('span', { class: 'cp-main' }, h('span', { class: 'cp-name' }, c.name), c.country ? h('span', { class: 'cp-ev' }, c.country) : null),
      (b => h('span', { class: `badge ${b.cls}` }, b.text))(checkpointBadge(c.status)));
  }));
  renderCpCard();
  $('cp-list').querySelector('[aria-pressed="true"]')?.after($('cp-card')); // open the card right under its row
}
/** Water layer, side by side on the two water dates (or just the later date when a side-by-side is not possible). */
function cpShowWater(c) {
  const [d1, d2] = c.waterDates || [];
  if (!d1) return;
  if (!layerAvailable('water')) { toast('info', 'The water layer is not available for this area yet.'); return; }
  const have = d => state.dates.includes(d);
  setLayer('water');
  if (have(d1) && have(d2) && d1 !== d2) { toggleCompare(true, { left: d1, right: d2, layer: 'water' }); return; }
  if (have(d2)) {
    if (state.comparing) toggleCompare(false);
    selectDate(d2);
    toast('info', `${fmtDate(d1)} is not a pass in this dataset, so no side-by-side is possible. Showing water on ${fmtDate(d2)} only.`);
  } else toast('warn', `Neither ${fmtDate(d1)} nor ${fmtDate(d2)} is a pass in this dataset, so the map was not moved.`);
}
/** One honest sentence about whether the change layer is the pair this check point asks about. */
function cpChangeNote(c) {
  if (!c.changePair) return '';
  const [a, b] = c.changePair, pair = changePair(), want = `${fmtShort(a)}→${fmtShort(b)}`;
  if (!layerAvailable('change')) return `The change layer is not available for this area yet (this check point asks about ${want}).`;
  if (!pair) return `The change layer’s date pair is not reported, so it cannot be confirmed to cover ${want}.`;
  return pair[0] === a && pair[1] === b ? `The change layer covers ${want}.` : `Change layer covers ${fmtShort(pair[0])}→${fmtShort(pair[1])}, not ${want}.`;
}
function cpShowChange(c) {
  if (!layerAvailable('change')) { toast('info', 'The change layer is not available for this area yet.'); return; }
  setLayer('change');
  const note = cpChangeNote(c);
  if (/not /.test(note)) toast('warn', note);
}
function cpOpenSpot(c) {
  const [lon, lat] = c.point;
  if (state.ready && !state.map.getBounds().contains([lon, lat])) state.map.easeTo({ center: [lon, lat], duration: ms(500) });
  loadSpot(lon, lat, null, { cpId: c.id });
}
function renderCpCard() {
  const host = $('cp-card'), c = cpById(state.cpSelected);
  host.hidden = !c; if (!c) { host.replaceChildren(); return; }
  const ev = c.evidence, s2b = ev.s2_before || {}, s2a = ev.s2_after || {};
  const facts = [
    isNum(ev.nisar_dark_km2) ? ['Radar darker area', `${fmt(ev.nisar_dark_km2)} km²${isNum(ev.nisar_drop_pct) ? ` (${fmt(ev.nisar_drop_pct, 0)}% drop)` : ''}`] : null,
    isNum(s2b.water_km2) ? [`Sentinel-2 water${validDate(s2b.date) ? ` · ${fmtShort(s2b.date)}` : ''}`, `${fmt(s2b.water_km2)} km²`] : null,
    isNum(s2a.water_km2) ? [`Sentinel-2 water${validDate(s2a.date) ? ` · ${fmtShort(s2a.date)}` : ''}`, `${fmt(s2a.water_km2)} km²${isNum(ev.s2_after_clear_pct) ? ` · ${fmt(ev.s2_after_clear_pct, 0)}% clear` : ''}`] : null,
  ].filter(Boolean);
  const dates = c.waterDates, change = c.changePair;
  const waterWhy = !dates ? 'No water dates for this check point' : !layerAvailable('water') ? 'Water layer not available yet' : '';
  const changeWhy = !change ? 'No change pair for this check point' : !layerAvailable('change') ? 'Change layer not available yet' : '';
  const btn = (label, onclick, disabled, why, primary) => h('button', { type: 'button', class: `btn${primary ? ' btn-p' : ''}`, onclick, disabled: !!disabled, title: why || null }, label);
  const changeNote = cpChangeNote(c);
  host.replaceChildren(
    h('div', { class: 'row-between' }, h('span', { class: 'eyebrow' }, `Check ${c.rank} · ${c.name}`),
      h('button', { type: 'button', class: 'ibtn sm', 'aria-label': 'Close check card', onclick: () => selectCheckpoint(null) }, svgIcon('M6 6l12 12M18 6L6 18', { size: 13, width: 2 }))),
    h('div', { class: 'row-gap' }, (b => h('span', { class: `badge ${b.cls}` }, b.text))(checkpointBadge(c.status)), h('span', { class: 'badge b-est' }, 'Estimate'),
      c.country ? h('span', { class: 'mono fine' }, c.country) : null),
    facts.length ? h('div', { class: 'cp-facts' }, facts.map(([k, v]) => h('div', {}, h('span', { class: 'k' }, k), h('span', { class: 'mono' }, v)))) : null,
    typeof ev.note === 'string' && ev.note ? h('p', { class: 'cp-text' }, ev.note) : null,
    checkpointRealCheckLine(c) ? h('p', { class: 'cp-text' }, h('strong', {}, checkpointRealCheckLine(c))) : null,
    h('div', { class: 'cp-actions' },
      btn(dates ? `Water: ${fmtShort(dates[0])} vs ${fmtShort(dates[1])}` : 'Water layer', () => cpShowWater(c), waterWhy, waterWhy, true),
      btn(change ? `Change ${fmtShort(change[0])}→${fmtShort(change[1])}` : 'Change layer', () => cpShowChange(c), changeWhy, changeWhy),
      btn('Spot chart at point', () => cpOpenSpot(c), false, '')),
    changeNote ? h('p', { class: `cp-text${/not /.test(changeNote) ? ' gap-warn' : ''}` }, changeNote) : null,
    c.expect ? h('p', { class: 'cp-text' }, h('strong', {}, 'Expect: '), c.expect) : null,
    c.recoveryDate ? h('p', { class: 'cp-text' }, h('strong', {}, 'Recovery check: '), `${fmtDate(c.recoveryDate)}${state.dates.includes(c.recoveryDate) ? ' (a pass here; step to it on the timeline)' : ' (not a pass in this dataset)'}`) : null,
    typeof c.source === 'string' && c.source ? h('p', { class: 'cp-text dim' }, h('strong', {}, 'Source: '), c.source) : null,
    h('div', { id: 'cp-verdict', class: 'cp-verdict', role: 'status' }),
    h('p', { class: 'cp-text cp-note' }, CP_NOTE));
  renderVerdict();
}
/** Single-pixel HH delta at the check point, once the spot chart opened from this check point has loaded. */
function renderVerdict() {
  const c = cpById(state.cpSelected);
  let nodes = [];
  if (c && c.waterDates) {
    const [d0, d1] = c.waterDates;
    if (state.spotPending === c.id) nodes = [h('span', { class: 'dim' }, 'Measuring…')];
    else if (state.series && state.seriesCp === c.id) {
      const v = checkpointVerdict(state.series, d0, d1);
      nodes = [h('div', { class: 'mono verdict-line' }, `Measured here: ΔHH = ${fmtDeltaDb(v.delta)}`),
        h('div', { class: `verdict-label v-${v.status}` }, verdictLabel(v)),
        h('div', { class: 'fine' }, `Single-pixel reading at the check point (HH on ${fmtShort(d1)} minus HH on ${fmtShort(d0)}), not an area average.`)];
    }
  }
  for (const id of ['cp-verdict', 'spot-verdict']) $(id)?.replaceChildren(...nodes);
}

/* ---------------- panels & mobile sheet ---------------- */
function setCollapsed(on) { body.classList.toggle('panels-collapsed', on); $('rail').hidden = !on; }
// A manual collapse/expand overrides the automatic one made by loadSpot(), so closing the spot card won't undo the user's choice.
$('collapse-left').addEventListener('click', () => { state.spotCollapsed = false; setCollapsed(true); });
document.querySelectorAll('[data-open-left]').forEach(el => el.addEventListener('click', () => { state.spotCollapsed = false; setCollapsed(false); }));
$('rail-outlines').addEventListener('click', () => setOutlines(!state.outlines));
$('show-events').addEventListener('click', () => setOutlines(!state.outlines));
$('m-outlines').addEventListener('click', () => setOutlines(!state.outlines));
$('m-recenter').addEventListener('click', fitArea);
$('m-layer').addEventListener('click', () => { setSheet('layers'); openSheet(); });
function openSheet(open = true) {
  body.classList.toggle('sheet-open', open);
  [0, 80, 320].forEach(t => setTimeout(() => state.map?.resize(), t)); // map shrinks to a strip above the sheet
  $('sheet-handle').setAttribute('aria-expanded', String(open)); $('sheet-handle').setAttribute('aria-label', open ? 'Collapse sheet' : 'Expand sheet');
}
function setSheet(name, sync = true) {
  body.dataset.sheet = name;
  // roving tabindex: only the selected tab is in the tab order; arrows move between tabs (handler below)
  document.querySelectorAll('[data-sheet-tab]').forEach(el => { const on = el.dataset.sheetTab === name; el.setAttribute('aria-selected', String(on)); el.tabIndex = on ? 0 : -1; });
  if (!sync) return;
  if (name === 'findings') setView('findings');
  if (name === 'regions' && state.view === 'findings') { setView(state.selected >= 0 ? 'evidence' : 'regions'); renderRegions(); }
}
document.querySelectorAll('[data-sheet-tab]').forEach((el, i, tabs) => {
  el.addEventListener('click', () => { setSheet(el.dataset.sheetTab); openSheet(); });
  el.addEventListener('keydown', event => {
    const move = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (event.key === 'Home' || event.key === 'End') { event.preventDefault(); const t = tabs[event.key === 'Home' ? 0 : tabs.length - 1]; t.focus(); t.click(); }
    else if (move) { event.preventDefault(); const t = tabs[(i + move + tabs.length) % tabs.length]; t.focus(); t.click(); }
  });
});
$('sheet-handle').addEventListener('click', () => openSheet(!body.classList.contains('sheet-open')));
function renderMobilePeak() {
  const el = $('m-peak'), peak = peakWater(state.summary);
  $('m-hint').textContent = state.date ? `${fmtShort(state.date)}${state.regions.length ? ' · TAP AN OUTLINE' : ''}` : '';
  if (!peak) { el.replaceChildren(); return; }
  el.replaceChildren(h('div', {}, h('div', { class: 'fine', style: 'font-size:12.5px' }, 'Peak open water'),
    h('div', { style: 'display:flex;align-items:baseline;gap:6px;margin-top:2px' }, h('span', { class: 'num' }, fmt(peak.value, peak.value >= 100 ? 0 : 1)), h('span', { class: 'unit' }, 'km²'))),
    h('div', { class: 'side' }, h('span', { class: 'badge b-est' }, 'Estimate'), h('span', { class: 'mono fine', style: 'font-size:11px' }, `on ${fmtDate(peak.date)}`)));
}

/* ---------------- area loading ---------------- */
function renderAreaHeader() {
  const aoi = state.aoi;
  $('area-name').textContent = aoi ? titleCase(aoi.name) : '—';
  $('m-area-name').textContent = aoi ? titleCase(aoi.name) : 'Study area';
  $('track-info').textContent = aoi ? trackLine(aoi) : '';
  $('area-story').textContent = aoi?.story || '';
  const badge = $('area-badge');
  const ready = !!state.summary, none = !state.dates.length, failed = !ready && !none && state.summaryStatus === 'error';
  badge.className = `badge ${ready ? 'b-ok' : failed ? 'b-err' : 'b-proc'}`;
  badge.title = failed ? `Findings could not be loaded${state.summaryError ? `: ${state.summaryError}` : ''}` : '';
  badge.replaceChildren(...(ready ? [svgIcon(ICON.check, { size: 10, width: 3 }), 'Ready'] : [none ? 'No passes' : failed ? 'Error' : 'Processing']));
  $('m-area-dot').style.background = ready ? 'var(--n14)' : failed ? 'var(--n11)' : 'var(--n9)';
  renderLimits();
  $('area-badges').replaceChildren(...(state.dates.length ? [h('span', { class: 'badge b-ext' }, `${state.dates.length} passes`),
    h('span', { class: 'badge b-ext' }, `${fmtShort(state.dates[0])} → ${fmtDate(state.dates.at(-1))}`)] : []));
}
/** availability.limitations (top level, plus the selected layer's) - fetched by the API but previously never shown. */
function renderLimits() {
  const host = $('area-limits');
  const list = v => (v && typeof v === 'object' && !Array.isArray(v) ? asList(Object.values(v)) : asList(v));
  const items = [...new Set([...list(state.availability?.limitations), ...list(state.availability?.layers?.[state.layer]?.limitations)])];
  host.hidden = !items.length;
  host.replaceChildren(...(items.length ? [h('summary', {}, 'Limits of this data'), h('ul', {}, items.map(t => h('li', {}, t)))] : []));
}
function rerenderArea() {
  renderAreaHeader(); renderCheckpoints(); renderLayerLists(); renderLegend(); renderTimeline(); renderDashboard(); renderRegions(); renderHud(); renderMobilePeak();
  if (state.comparing) renderCompare();
}
async function selectArea(name) {
  const aoi = state.aois.find(area => area.name === name); if (!aoi) return;
  pause(); hideToast(); closeSpot(); if (state.comparing) toggleCompare(false);
  const generation = ++state.generation; ++state.pointGeneration;
  state.aoi = aoi; $('aoi').value = name; $('m-aoi').value = name;
  state.checkpoints = checkpointsOf(aoi); state.cpSelected = null; // each AOI record may carry its own flood check points
  state.na = new Set(); hideNaOverlay();
  state.summary = null; state.summaryStatus = 'loading'; state.series = null; state.selected = -1;
  state.events = { type: 'FeatureCollection', features: [] }; state.regions = []; state.eventsStatus = 'none';
  state.dates = [...new Set((aoi.dates || []).filter(validDate))].sort();
  state.date = state.dates[0] || null;
  if (DERIVED.has(state.layer)) state.layer = 'hh';
  state.outlines = PERIOD_LAYERS.includes(state.layer);
  $('hud-cursor').textContent = '';
  state.availability = null;
  setView('findings'); rerenderArea(); refreshMaps(); eventLayers(); drawCheckpoints(); fitArea(); preloadDates();
  // Loaded independently of the summary: capability-driven layer gating must not wait on (or
  // require) a built summary, and a failed fetch falls back to layerAvailability()'s heuristic
  // rather than wrongly claiming every derived layer is ready.
  (async () => {
    try {
      const availability = await getJSON(areaPath('availability', aoi));
      if (generation !== state.generation) return;
      state.availability = availability;
    } catch {
      if (generation !== state.generation) return;
      state.availability = null;
    }
    renderLayerLists(); renderLegend(); renderAreaHeader(); renderCheckpoints(); renderHud();
  })();
  (async () => {
    if (state.ranges[name]) return;
    try { state.ranges[name] = await getJSON(areaPath('display-range', aoi)); } catch { return; }
    if (generation === state.generation) { renderLegend(); if (state.comparing) renderCompare(); }
  })();
  try {
    const summary = state.summaryCache.get(name) || await getJSON(areaPath('summary', aoi));
    if (generation !== state.generation) return;
    state.summary = summary; state.summaryStatus = 'ok'; state.summaryCache.set(name, summary);
  } catch (error) {
    if (generation !== state.generation) return;
    state.summaryStatus = error.status === 404 ? 'missing' : 'error'; state.summaryError = error.message;
  }
  rerenderArea(); refreshMaps(); renderStory();
  if (!state.summary) return;
  state.eventsStatus = 'loading'; renderRegions();
  try {
    const events = await getJSON(areaPath('events', aoi));
    if (generation !== state.generation) return;
    const feats = Array.isArray(events?.features) ? events.features : [];
    state.events = { type: 'FeatureCollection', features: feats.map((f, i) => ({ ...f, properties: { ...(f.properties || {}), _idx: i } })) };
    state.regions = regionList(state.events); state.eventsStatus = 'ok';
  } catch (error) {
    if (generation !== state.generation) return;
    state.eventsStatus = 'error'; state.eventsError = error.status === 404 ? 'This area has no change-region file yet.' : `Change regions unavailable: ${error.message}`;
  }
  eventLayers(); renderDashboard(); renderRegions(); renderMobilePeak();
}

/* ---------------- Story ---------------- */
async function goDance(name, date) {
  showTab('dance');
  if (state.aoi?.name !== name) await selectArea(name);
  setLayer('hh'); setOutlines(true);
  if (date) selectDate(date);
}
/** Story -> Dance for one flood check point: same as "Explore in Dance", then selects that check point (map box,
  * check card) on its later water date and opens the spot chart at its pin, so the claim can be checked directly. */
async function goCheckpoint(name, id) {
  showTab('dance');
  if (state.aoi?.name !== name) await selectArea(name);
  const c = cpById(id);
  if (!c) return;
  setLayer('hh'); setOutlines(false);
  if (c.waterDates && state.dates.includes(c.waterDates[1])) selectDate(c.waterDates[1]);
  selectCheckpoint(c.id);
  cpOpenSpot(c);
}
function storyThumb(aoi, dates) {
  // Real HH tiles for the LAST pass, framed on the AOI bbox (tiles outside the data return 204 and stay empty).
  // Independent of the summary on purpose: the thumbnail is built once per AOI, so tile requests are not
  // repeated every time findings arrive or the area is switched.
  const thumbDate = dates.at(-1);
  const t = Array.isArray(aoi.bbox) && aoi.bbox.length === 4 && aoi.bbox.every(Number.isFinite) ? tilesForBbox(aoi.bbox) : null;
  const thumb = h('div', { class: 'thumb' });
  if (!t) return thumb;
  const svg = document.createElementNS(SVGNS, 'svg');
  for (const [k, v] of Object.entries({ viewBox: t.view.join(' '), preserveAspectRatio: 'xMidYMid slice', width: '100%', height: '100%', role: 'img',
    'aria-label': `HH radar of ${titleCase(aoi.name)} on ${fmtDate(thumbDate)}` })) svg.setAttribute(k, String(v));
  for (const tl of t.tiles) {
    const img = document.createElementNS(SVGNS, 'image');
    for (const [k, v] of Object.entries({ x: tl.px, y: tl.py, width: 256.6, height: 256.6, preserveAspectRatio: 'none' })) img.setAttribute(k, String(v));
    // Deferred to idle time so the actively-viewed AOI's own tiles win the race for the tile server.
    const href = `${BASE}/${encodeURIComponent(aoi.name)}/tiles/hh/${encodeURIComponent(thumbDate)}/${t.z}/${tl.x}/${tl.y}.png`;
    const setHref = () => img.setAttribute('href', href);
    if (window.requestIdleCallback) requestIdleCallback(setHref, { timeout: 2000 }); else setTimeout(setHref, 300);
    svg.append(img);
  }
  thumb.append(svg, h('span', { class: 'lbl mono' }, `HH · ${fmtDate(thumbDate)}`));
  return thumb;
}
/** Static skeleton of one chapter (thumbnail included); the parts that depend on the summary are filled by updateChapter(). */
function buildChapter(aoi, i) {
  const dates = [...new Set(aoi.dates.filter(validDate))].sort();
  const refs = { aoi, dates, thumb: storyThumb(aoi, dates), badge: h('span', { class: 'badge b-proc' }), media: h('div', {}), lede: h('p', { class: 'ch-lede' }),
    peak: h('div', {}), claims: h('div', { class: 'claims' }), ctaBtn: h('button', { type: 'button', class: 'btn btn-p lg' }, 'Explore in Dance'), ctaNote: h('span', { class: 'mono fine', style: 'font-size:11px' }), sites: h('div', {}) };
  refs.section = h('section', { class: 'chapter', 'aria-labelledby': `ch-${aoi.name}` },
    h('div', { class: 'rule-head' }, h('span', { class: 'num' }, String(i + 1).padStart(2, '0')), h('i'), refs.badge),
    h('article', {},
      h('div', { class: 'ch-media' }, refs.thumb, refs.media),
      h('div', { class: 'ch-text' },
        h('div', {}, h('div', { class: 'mono ch-meta' }, `${titleCase(aoi.name)} · ${trackLine(aoi).replace(' · 12-DAY', '')} · ${fmtShort(dates[0])} → ${fmtDate(dates.at(-1))}`),
          h('h3', { id: `ch-${aoi.name}`, class: 'ch-title' }, titleCase(aoi.name)), refs.lede),
        refs.peak, refs.claims, refs.sites, h('div', { class: 'ch-cta' }, refs.ctaBtn, refs.ctaNote))));
  return refs;
}
/** Refresh badge, veil, steps, claims and CTA of a chapter. Never touches the thumbnail, so no tile is re-requested. */
function updateChapter(refs) {
  const { aoi, dates, thumb } = refs, summary = state.summaryCache.get(aoi.name);
  const failed = !summary && aoi.name === state.aoi?.name && state.summaryStatus === 'error';
  const steps = storySteps(summary), peak = peakWater(summary), tag = measuredTag(), prov = provenance();
  const fd = new Set(dates.map(d => d.slice(0, 4))).size > 1 ? fmtDate : fmtShort; // show the year when the passes span two
  refs.badge.className = `badge ${summary ? 'b-ok' : failed ? 'b-err' : 'b-proc'}`;
  refs.badge.textContent = summary ? 'Ready' : failed ? 'Error' : 'Processing';
  thumb.querySelector('.veil')?.remove();
  if (!summary) thumb.append(h('div', { class: 'veil mono' }, failed ? 'FINDINGS FAILED TO LOAD' : 'RAW IMAGES READY · FINDINGS PENDING'));
  const stepBtns = [['Before', steps.before], ['Peak water', steps.peak], ['After', steps.after]].filter(([, d]) => d)
    .map(([k, d], n) => h('button', { type: 'button', class: `step${k === 'Peak water' ? ' peak-step' : ''}`, onclick: () => goDance(aoi.name, d) },
      h('span', { class: 'k' }, `${n + 1} · ${k}`), h('span', { class: 'd' }, fd(d))));
  refs.media.replaceChildren(...(stepBtns.length ? [h('div', { class: 'eyebrow', style: 'margin-top:6px' }, 'Guided · tap a step to set the map'), h('div', { class: 'steps' }, stepBtns)] : []));
  const s = dates.length === 1 ? '' : 'es';
  const what = prov === 'real' ? `NISAR L-band pass${s}` : prov === 'synthetic' ? `synthetic radar-like pass${s} (demo data, not NISAR observations)` : `pass${s} (source unverified)`;
  refs.lede.textContent = `${dates.length} ${what} over this area, from ${fmtDate(dates[0])} to ${fmtDate(dates.at(-1))}.`;
  const claims = [];
  if (summary && peak && steps.before) {
    const after = steps.after ? `, and was ${fmt(summary.water_km2[steps.after])} km² by ${fd(steps.after)}` : '';
    claims.push(h('div', { class: 'claim c-meas' }, h('span', { class: 'tag c8' }, `● ${tag}`),
      h('span', {}, `Estimated open water went from ${fmt(summary.water_km2[steps.before])} km² on ${fd(steps.before)} to ${fmt(peak.value)} km² on ${fd(peak.date)}${after}.`)));
  }
  if (summary && isNum(summary.n_events)) claims.push(h('div', { class: 'claim c-meas' }, h('span', { class: 'tag c8' }, `● ${tag}`),
    h('span', {}, `${fmt(summary.n_events, 0)} candidate change region${summary.n_events === 1 ? '' : 's'} passed the brightness-change checks.`)));
  if (!summary) claims.push(h('div', { class: 'claim c-meas', style: 'opacity:.7' }, h('span', { class: 'tag c8' }, `● ${tag}`), h('span', { class: 'dim' }, failed ? 'Findings could not be loaded. Nothing measured is shown.' : 'Pending. Nothing measured is shown yet.')));
  if (aoi.story) claims.push(h('div', { class: 'claim c-ext' }, h('span', { class: 'tag' }, '↗ CONTEXT'), h('span', {}, aoi.story)));
  refs.claims.replaceChildren(...claims);
  refs.peak.replaceChildren(...(peak ? [h('div', { class: 'ch-peak' }, h('div', {}, h('div', { class: 'peak-label' }, 'Peak open water'),
      h('div', { class: 'peak' }, h('span', { class: 'num' }, fmt(peak.value, peak.value >= 100 ? 0 : 1)), h('span', { class: 'unit' }, 'km²'))),
      h('div', { style: 'display:flex;flex-direction:column;align-items:flex-start;gap:6px' }, h('span', { class: 'badge b-est' }, 'Estimate'),
        h('span', { class: 'mono fine', style: 'font-size:12px' }, `ON ${fmtDate(peak.date)}${peak.ratio ? ` · ${peak.ratio.toFixed(1)}× ${fmtShort(peak.first)}` : ''}`)))]
    : !summary ? [h('div', { class: 'ch-pending' }, h('div', {}, h('strong', {}, failed ? 'Findings could not be loaded' : 'Findings are still processing'), h('p', {}, 'We show no numbers until they are ready. You can already scrub the raw radar images.')))] : []));
  refs.peak.hidden = !refs.peak.childNodes.length;
  const openDate = steps.peak || dates[0];
  refs.ctaBtn.onclick = () => goDance(aoi.name, openDate);
  refs.ctaNote.textContent = `OPENS AT ${fmtShort(openDate)} · HH · OUTLINES ON`;
  // Flood check points (config.py, same list as the Dance tab): rough preview/Sentinel-2 candidates, each with its
  // recorded real-data check, so the Story never presents an unverified point as confirmed.
  const cps = checkpointsOf(aoi);
  const cpRow = c => { const b = checkpointBadge(c.status), ev = checkpointEvidenceLine(c);
    return h('button', { type: 'button', class: 'site', onclick: () => goCheckpoint(aoi.name, c.id) },
      h('span', { class: 'k' }, `${c.rank} · ${c.name} `, h('span', { class: `badge ${b.cls}` }, b.text)),
      h('span', { class: 'd' }, checkpointRealCheckLine(c) || 'Not yet checked against real data'),
      ev ? h('span', { class: 'd s2' }, `First look: ${ev} (rough, from preview images)`) : null); };
  refs.sites.replaceChildren(...(cps.length ? [h('div', { class: 'sites' },
    h('div', { class: 'eyebrow', style: 'margin-top:4px' }, 'Flood check points · candidates, checked against real NISAR'),
    cps.slice(0, 2).map(cpRow),
    cps.length > 2 ? fold(`sites-${aoi.name}`, `${cps.length - 2} more check points`, h('div', { class: 'fold-stack' }, cps.slice(2).map(cpRow))) : null)] : []));
  refs.sites.hidden = !cps.length;
}
function renderStory() {
  const withData = state.aois.filter(a => (a.dates || []).some(validDate));
  const later = state.aois.filter(a => !(a.dates || []).some(validDate));
  // Chapters (and their tile thumbnails) are built only when the set of areas/dates/bboxes changes; every other
  // call just refreshes badges and text. Previously each call (startup x3, every area switch) rebuilt every thumbnail.
  const key = JSON.stringify(withData.map(a => [a.name, [...new Set(a.dates.filter(validDate))].sort(), a.bbox]));
  if (key !== state.storyKey) {
    state.storyKey = key; state.storyRefs = new Map();
    withData.forEach((aoi, i) => state.storyRefs.set(aoi.name, buildChapter(aoi, i)));
    $('story-cards').replaceChildren(...[...state.storyRefs.values()].map(r => r.section));
  }
  for (const refs of state.storyRefs.values()) updateChapter(refs);
  const cta = $('story-cta'); cta.hidden = !withData.length;
  if (withData.length) {
    cta.textContent = `Start with the ${titleCase(withData[0].name)} →`;
    cta.onclick = () => document.querySelector('.chapter')?.scrollIntoView({ behavior: reducedMotion.matches ? 'auto' : 'smooth', block: 'start' });
  }
  $('story-later').hidden = !later.length;
  $('later-cards').replaceChildren(...later.map((aoi, i) => h('div', { class: 'later-card' },
    h('div', { class: 'mono fine', style: 'font-size:11px' }, `${String(withData.length + i + 1).padStart(2, '0')} · ${aoi.track || ''}`),
    h('div', { class: 't' }, titleCase(aoi.name)), h('p', {}, aoi.story || 'No passes ingested yet.'))));
}

/* ---------------- catalogue ---------------- */
async function loadCatalog() {
  linkStatus('busy', 'LOADING…');
  try {
    const aois = await getJSON(`${BASE}/aois`);
    state.aois = Array.isArray(aois) ? aois : [];
    netError(null); linkStatus('ok', 'DATA LINK OK');
    const options = () => state.aois.map(aoi => h('option', { value: aoi.name }, `${titleCase(aoi.name)}${aoi.has_summary ? '' : (aoi.dates || []).length ? ' · processing' : ' · no passes'}`));
    $('aoi').replaceChildren(...options()); $('m-aoi').replaceChildren(...options());
    renderStory();
    const chosen = state.aois.find(aoi => aoi.name === state.aoi?.name) || state.aois.find(aoi => aoi.has_summary) || state.aois.find(aoi => (aoi.dates || []).length) || state.aois[0];
    if (chosen) await selectArea(chosen.name);
    else { state.aoi = null; rerenderArea(); }
    await Promise.all(state.aois.filter(aoi => aoi.has_summary && !state.summaryCache.has(aoi.name)).map(async aoi => {
      try { state.summaryCache.set(aoi.name, await getJSON(areaPath('summary', aoi))); } catch { /* summary may not be published yet */ }
    }));
    renderStory();
  } catch (error) {
    netError(`${error.message}. Nothing is cached, so no data is shown.`);
    $('dashboard').replaceChildren(h('p', { class: 'status-line' }, 'Study areas unavailable until the data server responds.'));
  }
}
async function refreshCatalog() { state.summaryCache.clear(); $('refresh').disabled = true; try { await loadCatalog(); } finally { $('refresh').disabled = false; } }
$('refresh').addEventListener('click', refreshCatalog);
$('net-retry').addEventListener('click', start);
$('aoi').addEventListener('change', () => selectArea($('aoi').value));
$('m-aoi').addEventListener('change', () => selectArea($('m-aoi').value));

/* ---------------- keyboard ---------------- */
document.addEventListener('keydown', event => {
  if (body.dataset.screenActive !== 'dance' || event.ctrlKey || event.metaKey || event.altKey) return;
  const t = event.target;
  // Escape is handled first: it must close cards even while a slider, tab or select has focus.
  if (event.key === 'Escape') {
    if (!$('help-pop').hidden) { $('help-pop').hidden = true; $('help').setAttribute('aria-expanded', 'false'); }
    else if (!$('spot-panel').hidden) closeSpot();
    else if (state.view !== 'findings') { state.selected = -1; highlightRegion(); setView('findings'); }
    else if (state.comparing) toggleCompare(false);
    else if (state.cpSelected) selectCheckpoint(null);
    return;
  }
  // Space/arrows/C belong to the focused control for these (legend <summary>, inputs, sliders, tabs, selects).
  if (t.closest?.('input, select, textarea, summary, [contenteditable], [role="slider"], [role="tab"]')) return;
  if (t.closest?.('button, a') && (event.key === ' ' || event.key === 'Enter')) return;
  if (event.key === ' ') { event.preventDefault(); play(); }
  else if (event.key === 'ArrowLeft') { event.preventDefault(); pause(); step(-1); }
  else if (event.key === 'ArrowRight') { event.preventDefault(); pause(); step(1); }
  else if (event.key === 'c' || event.key === 'C') toggleCompare(!state.comparing);
});

/* ---------------- dataset provenance (GET /api/nisar/dataset) ---------------- */
// Persistent disclosure, never auto-hidden: a demo/synthetic bundle must stay visibly marked on
// every screen, and a dataset that fails to load must show an explicit "unknown" state rather
// than silently falling back to an assumed demo or real reading.
/** Static page copy that talks about the data source: real wording only when the dataset is confirmed real. */
function applyWording() {
  const prov = provenance(), set = (id, text) => { $(id).textContent = text; };
  const tail = 'A change happened somewhere between two passes. Areas are estimates; colours show proposed causes, not confirmed ones.';
  set('hero-eyebrow', prov === 'real' ? 'NISAR · L-band radar · NASA–ISRO' : prov === 'synthetic' ? 'DEMO · synthetic radar-like data' : 'Radar data · source unverified');
  set('key-meas-tag', `● ${measuredTag()}`);
  set('key-meas-text', prov === 'real' ? 'Brightness, dates and areas taken from NISAR passes. Solid frame.'
    : prov === 'synthetic' ? 'Numbers computed from the synthetic demo data shown here, not from real NISAR passes. Solid frame.'
    : 'Numbers computed from the data shown here; its source is unverified. Solid frame.');
  set('help-note', prov === 'real' ? `Dates are real satellite passes. ${tail}`
    : `Dates are the pass dates in this dataset (${prov === 'synthetic' ? 'synthetic demo dates, not real acquisitions' : 'source unverified'}). ${tail}`);
  set('story-foot-text', prov === 'real' ? `Radar: NISAR (NASA–ISRO), L-band SAR. Dates are real satellite passes; ${tail.charAt(0).toLowerCase()}${tail.slice(1)}`
    : prov === 'synthetic' ? `Demo: synthetic radar-like data, not NISAR or any NASA–ISRO observation. Dates are demo pass dates. ${tail}`
    : `Data source unverified. ${tail}`);
  updateAttribution(); renderHud(); renderStory();
  if (state.summary) renderDashboard();
  if (state.view === 'evidence' && state.selected >= 0) showRegion(state.selected);
}
function applyDataset(dataset) {
  state.dataset = dataset;
  const demo = dataset.mode === 'demo' || dataset.synthetic === true;
  const banner = $('demo-banner');
  banner.hidden = !demo;
  banner.dataset.state = demo ? 'demo' : 'real';
  $('demo-banner-text').textContent = demo
    ? (dataset.disclosure || 'Demo — synthetic radar-like data. Not NASA observations.')
    : '';
  const version = dataset.dataset_version ? String(dataset.dataset_version).slice(0, 12) : 'unknown version';
  const badge = $('dataset-badge');
  badge.hidden = false;
  badge.className = `badge ${demo ? 'b-disclosure' : 'b-real'}`;
  badge.textContent = `${demo ? 'DEMO' : 'REAL'} · ${version}`;
  badge.title = demo
    ? (dataset.disclosure || 'Synthetic demonstration dataset; not NASA/ISRO observations.')
    : `Dataset version ${dataset.dataset_version || 'unknown'}. ${dataset.provenance_url ? `Source: ${dataset.provenance_url}.` : 'No provenance URL supplied.'} Real-mode means NISAR-derived, not independently validated accuracy.`;
  syncBannerOffset(); applyWording();
}
function applyDatasetUnknown(message) {
  state.dataset = null;
  const banner = $('demo-banner');
  banner.hidden = false; banner.dataset.state = 'unknown';
  $('demo-banner-text').textContent = `Dataset provenance unknown (${message}). Treat everything on this screen as unverified.`;
  const badge = $('dataset-badge');
  badge.hidden = false; badge.className = 'badge'; badge.textContent = 'PROVENANCE UNKNOWN'; badge.title = message;
  syncBannerOffset(); applyWording();
}

/* ---------------- start ---------------- */
async function start() {
  if (SAMPLE) {
    $('sample-badge').hidden = false; $('sample-banner').hidden = false; $('sample-mark').hidden = false; syncBannerOffset();
    setTimeout(() => { $('sample-banner').hidden = true; syncBannerOffset(); }, 8000);
  }
  const maps = state.map ? Promise.resolve() : initMaps().catch(error => toast('warn', error.message));
  try {
    applyDataset(await getJSON(`${BASE}/dataset`));
  } catch (error) {
    applyDatasetUnknown(error.message);
  }
  try {
    state.layers = await getJSON(`${BASE}/layers`);
  } catch (error) { netError(`Layer catalogue unavailable: ${error.message}.`); return; }
  try { state.modeGaps = (await getJSON(`${BASE}/mode`)).gaps || []; } catch { state.modeGaps = []; }
  renderLayerLists(); renderLegend();
  await loadCatalog(); await maps; setSwipe(50);
}
start().catch(error => netError(`Application could not start: ${error.message}`));
window.addEventListener('pagehide', pause);
