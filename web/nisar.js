// Generated with AI assistance (Claude Code) — reviewed by lane UI / pending human review
import {
  h, getJSON, validDate, dayNum, daysBetween, fmtDate, fmtShort, isNum, timelineGaps, waterEntries, peakWater,
  storySteps, explanationOf, driverOf, regionList, regionAt, confidenceSegments, niceScale, tilesForBbox,
  snapToPass, nextPassEstimate, swipeDelta, compareChips,
  asList, provenanceOf, changePairOf, pairSpansGap, spotErrorMessage,
  bboxBounds, bboxRing, checkpointsOf, checkpointEvidenceLine, checkpointVerdict, fmtDeltaDb, verdictLabel,
  checkpointBadge, checkpointRealCheckLine, checkpointRadarLine, checkpointOpticalLine, peakOf, headlineChange, storyPair, driverGroupsOf,
} from './common.js';
import { PLACES, PRIMER, DRIVER_GROUPS, NEXT_INTRO, LIMITS_ALL, SOURCES, TEAM } from './story_content.js';
import { renderChart, renderWaterChart } from './chart.js';

const BASE = '/api/nisar';
const $ = id => document.getElementById(id);
const body = document.body;
const SVGNS = 'http://www.w3.org/2000/svg';
const fmt = (value, digits = 1) => isNum(value) ? value.toLocaleString('en-US', { maximumFractionDigits: digits, minimumFractionDigits: 0 }) : '—';
const signed = v => isNum(v) ? `${v < 0 ? '▼ −' : '▲ +'}${Math.abs(v).toFixed(1)} dB` : '—';
const titleCase = value => String(value).replaceAll('_', ' ').replace(/\b\w/g, c => c.toUpperCase());
const PASS_LAYERS = ['hh', 'hv', 'water', 'fv', 'burn', 'melt'];
const PERIOD_LAYERS = ['change', 'moves'];
const DERIVED = new Set(['water', 'fv', 'burn', 'melt', 'change', 'moves']);
const AGGREGATE = new Set(['change', 'moves']);
const CODES = { hh: 'HH', hv: 'HV', water: 'WATER MASK', fv: 'FLOODED VEG', burn: 'BURN SCAR', melt: 'WET SNOW', change: 'CHANGE Δ', moves: 'YEARLY MOVE' };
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
  view: 'findings', toastKey: null, toastTimer: null, terrain: null, view3d: false, exag: 1, water3d: null, water3dCache: new Map(), shadowWhyOpen: false, veg: null, vegOn: false, vegMesh: null,
  loaded: new Set(), preloading: false, preloadTotal: 0, na: new Set(), labels: [], radarSeq: 0, ranges: {}, synth: {}, folds: new Set(),
  spotCollapsed: false, attribution: null, storyKey: null, storyRefs: new Map(), storyStatic: false, storyTerrain: {}, storyCband: {}, storyFire: {}, storyOptical: {}, compareCompact: false,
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
/* ---------------- "why some dark areas aren't water" (terrain screen, orion/nisar/water_screen.py) ---------------- */
const SHADOW_SLOPE_DEG = 10;
function svgEl(tag, attrs = {}, ...children) {
  const el = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  for (const c of children.flat()) if (c != null) el.append(typeof c === 'string' ? document.createTextNode(c) : c);
  return el;
}
/** Side-looking radar over a valley: calm water and a slope hidden behind a ridge both come back dark. */
function shadowDiagram() {
  // Drawn to scale for a ~40° look angle (NISAR's swath spans roughly 33–47° from vertical): every pulse travels
  // parallel at slope 1.19 (dy/dx). The back slope (3.3) is steeper than the pulses, so part of it is never hit.
  const t = (x, y, s, anchor = 'start', fill = '#D8DEE9') => svgEl('text', { x, y, 'font-size': 10, fill, 'text-anchor': anchor, 'font-family': 'Inter, sans-serif' }, s);
  const ray = (x1, y1, x2, y2, extra = {}) => svgEl('line', { x1, y1, x2, y2, stroke: '#EBCB8B', 'stroke-width': 1.1, 'stroke-dasharray': '3 2', ...extra });
  return svgEl('svg', { viewBox: '0 0 260 160', class: 'shadow-diagram', role: 'img', 'aria-label': 'Diagram: radar pulses arrive at an angle. Calm water reflects them away from the satellite, and a steep slope behind a ridge is never reached. Both send nothing back and look dark.' },
    svgEl('defs', {}, svgEl('marker', { id: 'sd-arrow', viewBox: '0 0 6 6', refX: 5, refY: 3, markerWidth: 5, markerHeight: 5, orient: 'auto' }, svgEl('path', { d: 'M0 0 L6 3 L0 6 Z', fill: '#EBCB8B' }))),
    t(6, 14, 'NISAR pulses arrive at an angle', 'start', '#88C0D0'),
    // terrain: flat valley with a lake, gentle front slope, ridge at (150,45), steep back slope, flat valley
    svgEl('path', { d: 'M0 118 L95 118 L150 45 L172 118 L260 118 L260 160 L0 160 Z', fill: '#3B4252', stroke: '#4C566A', 'stroke-width': 1 }),
    svgEl('rect', { x: 28, y: 115.5, width: 44, height: 4, rx: 1, fill: '#5E81AC' }),
    // shadow: back slope + ground the pulses can't reach (grazing ray through the ridge meets the ground at x=211)
    svgEl('path', { d: 'M150 45 L172 118 L211 118 Z', fill: '#6E6378', opacity: 0.9 }),
    // pulses (parallel)
    ray(8, 59, 50, 109),
    ray(50, 109, 92, 59, { 'marker-end': 'url(#sd-arrow)' }),             // mirror bounce away
    ray(100, 22, 150, 45),
    ray(150, 45, 211, 118, { opacity: 0.45 }),                              // grazes the ridge, passes over the shadow
    t(94, 70, 'bounces away', 'start', '#B4BDCB'),
    t(6, 136, 'calm water → dark', 'start', '#A9C3E0'),
    t(254, 136, 'radar shadow → dark', 'end', '#C9BFD4'),
    t(254, 150, '(slope hidden behind ridge)', 'end', '#B4BDCB'));
}
/** Numbers + reason for the selected pass; null when this area has no terrain screen. */
function shadowExplainer({ compact = false } = {}) {
  const s = state.summary, d = state.date;
  const dark = s?.dark_on_slope_km2?.[d], water = s?.water_km2?.[d];
  if (!isNum(dark) || !isNum(water)) return null;
  const share = dark + water > 0 ? Math.round(100 * dark / (dark + water)) : 0;
  const why = h('details', { class: 'shadow-why', ontoggle: e => { state.shadowWhyOpen = e.target.open; } },
    h('summary', {}, 'Why are some dark areas not counted as water?'),
    shadowDiagram(),
    h('p', {}, 'Radar sees calm water as dark because the smooth surface reflects the pulse away like a mirror. ',
      'But NISAR looks sideways, so on steep mountainsides facing away from it, the ground is hidden behind the ridge and ',
      'sends nothing back either. That is called radar shadow, and it is just as dark as water.'),
    h('p', {}, `Still water can only rest on near-flat ground. So a dark pixel is counted as water only if the slope there is `,
      h('b', {}, `${SHADOW_SLOPE_DEG}° or less`), ' (measured from the Copernicus GLO-30 elevation model), or if ESA WorldCover independently maps permanent water there (that keeps real rivers in steep gorges). ',
      'Every other dark pixel is shown in ', h('span', { class: 'chip-sw inline shadow' }), ' and is not counted.'),
    h('p', { class: 'fine' }, 'This is a terrain rule, not a measurement of the shadow itself. Changing the cutoff to 5° or 15° moves the water total by under 0.1 km² here.'));
  if (state.shadowWhyOpen) why.open = true;
  return h('div', { class: `shadow-note${compact ? ' compact' : ''}` },
    h('div', { class: 'shadow-stats' },
      h('div', {}, h('span', { class: 'chip-sw', style: 'background:#5E81AC' }), h('span', {}, 'Counted as water'), h('span', { class: 'mono' }, `${fmt(water, 2)} km²`)),
      h('div', {}, h('span', { class: 'chip-sw shadow' }), h('span', {}, 'Dark on a slope · likely radar shadow'), h('span', { class: 'mono' }, `${fmt(dark, 2)} km²`)),
      h('div', { class: 'mono fine' }, `${fmtShort(d)} · ${share}% of the dark pixels sit on slopes where water can’t rest`)),
    why);
}
function openShadowWhy() {
  state.shadowWhyOpen = true;
  if (state.layer !== 'water' && layerAvailable('water')) setLayer('water'); else renderLegend();
  setCollapsed(false);
  if (matchMedia('(max-width: 760px)').matches) { setSheet('layers'); openSheet(); }
  requestAnimationFrame(() => document.querySelector('#legend .shadow-why')?.scrollIntoView({ block: 'nearest', behavior: reducedMotion.matches ? 'auto' : 'smooth' }));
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
    ...legendBody(key), ...(key === 'water' ? [shadowExplainer()] : []), more, h('hr', { class: 'legend-sep' }), ...driverLegend());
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
  const w = state.summary?.water_km2?.[state.date], noWater = state.summary?.water_rules === false;
  const burn = state.summary?.burn_km2?.[state.date], melt = state.summary?.melt_km2;
  $('pass-water').textContent = state.comparing && state.compareDate ? `L ${fmtShort(state.date)} · R ${fmtShort(state.compareDate)}`
    : noWater && melt && Object.keys(melt).length ? (isNum(melt[state.date]) ? `wet snow ${fmt(melt[state.date])} km² est.` : 'dry-snow reference pass')
    : noWater ? (isNum(burn) && burn > 0 ? `forest HV drop ${fmt(burn)} km² est.` : 'water not estimated here')
    : isNum(w) ? `water ${fmt(w)} km² est.` : state.summary ? 'water — no estimate' : 'raw radar · findings pending';
}
function selectDate(date) {
  if (!state.dates.includes(date)) return;
  hideToast(); // a stale "no data on <old date>" toast must not linger describing a date the user already left
  state.date = date;
  updateTimelineMarks(); renderHud(); renderLayerLists(); refreshMaps(); updateWaterMarker(); renderMobilePeak();
  if (state.layer === 'water') renderLegend(); // per-pass water vs radar-shadow numbers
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
  state.map.addControl(new maplibregl.NavigationControl({ showCompass: true, visualizePitch: true }), 'bottom-right');
  state.map.setMaxPitch(0); state.map.dragRotate.disable(); state.map.touchPitch.disable(); // 2D until 3D is chosen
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
  if (params.has('debug')) window.__nisarMap = state.map; // opt-in hook for automated browser checks only
  state.ready = true; updateScale(); refreshMaps(); eventLayers(); updateAoiBboxLayer(state.map); drawCheckpoints(); applyTerrain(); fitArea();
}
function fitPadding() {
  return matchMedia('(max-width: 760px)').matches ? { top: 70, bottom: 200, left: 20, right: 70 } : { top: 40, bottom: 170, left: (body.classList.contains('panels-collapsed') ? 84 : 352), right: (body.classList.contains('right-collapsed') ? 140 : 392) };
}
function fitArea() {
  const bbox = state.aoi?.bbox;
  if (state.ready) updateAoiBboxLayer(state.map);
  if (state.ready && Array.isArray(bbox) && bbox.length === 4 && bbox.every(Number.isFinite)) {
    const padding = fitPadding(), is3d = state.view3d && !!state.terrain;
    state.map.fitBounds([[bbox[0], bbox[1]], [bbox[2], bbox[3]]], { padding, duration: ms(650), pitch: is3d ? PITCH_3D : 0, bearing: is3d ? -20 : 0, freezeElevation: true });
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
  let url = state.aoi && date && layer && layerAvailable(layer) ? tileUrl(layer, date) : null;
  if (url && map === state.map && layer === 'water' && water3dActive(date)) url += '?codes=2';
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
  updateWater3d(); updateVegetation();
}

/* ---------------- 3D terrain ---------------- */
// Real elevation (Copernicus DEM GLO-30, precomputed Terrarium tiles from GET {aoi}/terrain) under the same
// NISAR raster layers. Only AOIs where 3D is accurate and explanatory have terrain built
// (docs/plans/2026-11-14-3d-terrain.md §3); elsewhere the 3D button is disabled with the reason, never faked.
const PITCH_3D = 60, MAX_PITCH = 70;
async function loadTerrain(aoi, generation) {
  state.terrain = null; renderView3d();
  let meta = null;
  try { meta = await getJSON(areaPath('terrain', aoi)); } catch { meta = null; }
  if (generation !== state.generation) return;
  state.terrain = meta && meta.tiles_url && Array.isArray(meta.bounds) ? meta : null;
  if (!state.terrain && state.view3d) state.view3d = false;
  // Each area sets its own height-exaggeration limit and starting value: mountains open at 1× (true scale); a flat
  // floodplain opens exaggerated, because at 1× it is indistinguishable from a 2D map. Always labelled.
  const max = Number(state.terrain?.max_exaggeration) || 3;
  const start = Math.min(max, Number(state.terrain?.default_exaggeration) || 1);
  Object.assign($('exag'), { max: String(max), step: max > 3 ? '1' : '0.5', value: String(start) }); state.exag = start;
  applyTerrain(); renderView3d();
}
function terrainOff(map) {
  if (map.getTerrain?.()) map.setTerrain(null);
  if (map.getLayer('terrain-hillshade')) map.removeLayer('terrain-hillshade');
  for (const id of ['terrain-dem', 'terrain-hs']) if (map.getSource(id)) map.removeSource(id);
  map.__terrainUrl = null;
}
function terrainOn(map, t) {
  if (map.__terrainUrl !== t.tiles_url) {
    terrainOff(map);
    const src = { type: 'raster-dem', tiles: [t.tiles_url], tileSize: t.tile_size || 256, encoding: 'terrarium',
      minzoom: t.minzoom, maxzoom: t.maxzoom, bounds: t.bounds, attribution: t.attribution };
    // Separate sources for the mesh and the shading, as MapLibre recommends (they cache at different zooms).
    map.addSource('terrain-dem', src); map.addSource('terrain-hs', { ...src });
    // Shaded relief sits under the radar: visible only in the margin around the swath and in data gaps.
    map.addLayer({ id: 'terrain-hillshade', type: 'hillshade', source: 'terrain-hs',
      paint: { 'hillshade-shadow-color': '#1d2129', 'hillshade-highlight-color': '#5b6476', 'hillshade-accent-color': '#2E3440', 'hillshade-exaggeration': 0.55 } },
      map.getLayer('aoi-bbox-fill') ? 'aoi-bbox-fill' : undefined);
    map.__terrainUrl = t.tiles_url;
  }
  map.setTerrain({ source: 'terrain-dem', exaggeration: state.exag });
}
function applyTerrain() {
  if (!state.ready) return;
  const on = state.view3d && state.terrain, moving = state.map.isMoving(); // read first: setTerrain() stops a flight
  for (const map of [state.map, state.compareMap]) (on ? terrainOn(map, state.terrain) : terrainOff(map));
  state.map.setMaxPitch(on ? MAX_PITCH : 0);
  state.map.dragRotate[on ? 'enable' : 'disable'](); state.map.touchPitch[on ? 'enable' : 'disable']();
  // freezeElevation: MapLibre otherwise keeps the centre elevation frozen at its value when the ease started
  // (0 m before the DEM tiles load), leaving the camera inside 4-7 km mountains until the user drags the map.
  // A tilt started mid-flight (e.g. 3D switched on right after choosing an area) would cancel the fly-to and leave
  // the camera over the previous area, so while the map is still moving, redo the area fit (it sets the tilt too).
  if (moving) fitArea();
  else if (on && state.map.getPitch() < 5) state.map.easeTo({ pitch: PITCH_3D, bearing: -20, duration: ms(900), freezeElevation: true });
  else if (!on && (state.map.getPitch() || state.map.getBearing())) state.map.easeTo({ pitch: 0, bearing: 0, duration: ms(600), freezeElevation: true });
  refreshMaps(); // switches the water layer between flat pixels and 3D surfaces
}
function setView3d(on) {
  if (on && !state.terrain) return;
  state.view3d = on; body.classList.toggle('view-3d', on);
  applyTerrain(); renderView3d();
}
function renderView3d() {
  const t = state.terrain, on = state.view3d && !!t;
  $('v3d-on').disabled = !t;
  $('v3d-on').title = t ? 'Show the radar draped on real terrain' : 'No 3D terrain for this area yet: 3D is only built where the elevation data is accurate enough to explain the change.';
  $('v3d-on').setAttribute('aria-pressed', String(on)); $('v3d-off').setAttribute('aria-pressed', String(!on));
  $('exag-wrap').hidden = !on; $('terrain-note').hidden = !on;
  $('veg-toggle').hidden = !(on && state.veg); $('veg-toggle').setAttribute('aria-pressed', String(!!state.vegOn));
  const flat = Number(t?.default_exaggeration) > 1;
  $('exag-val').textContent = state.exag === 1 ? `1× true scale${flat ? ' (flat plain: looks 2D)' : ''}` : `${state.exag}× taller than real`;
  $('terrain-note').textContent = t ? `Terrain: ${t.source.split(' (')[0]}${/bare/i.test(t.surface_type || '') ? ' bare earth' : ''} · ${t.surface_epoch} · ±${t.relative_accuracy_m ?? 4} m rel.` : '';
  $('terrain-note').title = t ? `${t.source}. ${t.surface_type}. Heights: ${t.vertical_datum}. Accuracy: ${t.accuracy}. ${t.attribution}` : '';
}
/* ---------------- 3D water surfaces ---------------- */
// Precomputed per pass by orion/nisar/water3d.py from the terrain-screened NISAR water mask + the DEM: permanent
// water drawn at the DEM's own water-surface height (depth not measured), new water at a level interpolated from
// its shoreline (FwDET), water on mapped snow flagged as possibly wet snow. Where NASA SWOT measured the water
// surface within 3 days, that measured level is used instead, and depth = SWOT level - bare ground. Depth is
// coloured only where it exceeds the DEM's relative error (u_acc); shallower water is one uniform sheet.
// Vertex: float32 [dx, dy, level_m, depth_m, kind], dx/dy relative to a float64 Web-Mercator origin.
const WATER_LIFT_M = 1.5; // keeps a surface at exactly DEM height from z-fighting with the terrain mesh (< DEM accuracy)
const water3dActive = (date = state.date) => !!(state.view3d && state.terrain && state.water3d && state.layer === 'water' && state.water3d.dates?.[date]);
async function loadWater3d(aoi, generation) {
  state.water3d = null; state.water3dCache = new Map();
  let idx = null;
  try { idx = await getJSON(areaPath('water3d', aoi)); } catch { idx = null; }
  if (generation !== state.generation) return;
  state.water3d = idx && idx.bin_url && Array.isArray(idx.origin) ? idx : null;
  refreshMaps();
}
async function water3dMesh(date) {
  const key = `${state.aoi?.name}|${date}`;
  if (!state.water3dCache.has(key)) {
    const meta = state.water3d.dates[date];
    const p = fetch(state.water3d.bin_url.replace('{date}', encodeURIComponent(date))).then(r => {
      if (!r.ok) throw new Error(`water mesh ${r.status}`); return r.arrayBuffer();
    }).then(buf => ({ verts: new Float32Array(buf, 0, meta.vertices * 5), index: new Uint32Array(buf, meta.vertices * 20, meta.indices) }));
    state.water3dCache.set(key, p);
  }
  return state.water3dCache.get(key);
}
function mat4Mul(a, b) { // column-major 4×4, float64
  const o = new Array(16);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) {
    o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
  }
  return o;
}
function water3dLayer() {
  const VS = `
    attribute vec2 a_xy; attribute float a_level; attribute float a_depth; attribute float a_kind;
    uniform mat4 u_matrix; uniform float u_zscale; uniform float u_zoff;
    varying float v_depth; varying float v_kind;
    void main() {
      v_depth = a_depth; v_kind = a_kind;
      gl_Position = u_matrix * vec4(a_xy, (a_level * u_zscale + u_zoff), 1.0);
    }`;
  const FS = `
    precision mediump float;
    uniform float u_acc;
    varying float v_depth; varying float v_kind;
    void main() {
      vec4 c;
      if (v_kind > 1.5) { // on mapped snow/ice: maybe wet snow, drawn pale and striped
        float s = step(0.5, fract((gl_FragCoord.x + gl_FragCoord.y) / 10.0));
        c = vec4(mix(vec3(0.72, 0.77, 0.84), vec3(0.55, 0.60, 0.68), s), 0.55);
      } else if (v_depth < -1.5) { // new water whose depth the elevation data can't resolve: one uniform sheet
        c = vec4(0.53, 0.75, 0.84, 0.62);
      } else if (v_depth < 0.0) { // permanent water: surface only, depth not measured
        c = vec4(0.37, 0.56, 0.78, 0.72);
      } else if (v_depth < u_acc) { // shallower than the elevation model's error: same sheet as "not resolvable"
        c = vec4(0.53, 0.75, 0.84, 0.62);
      } else { // measurably deep: u_acc -> u_acc + 3 m, mid -> deep blue
        float t = clamp((v_depth - u_acc) / 3.0, 0.0, 1.0);
        c = vec4(mix(vec3(0.33, 0.58, 0.80), vec3(0.08, 0.20, 0.47), t), 0.72 + 0.2 * t);
      }
      gl_FragColor = vec4(c.rgb * c.a, c.a);
    }`;
  const layer = {
    id: 'water3d', type: 'custom', renderingMode: '3d', mesh: null, date: null,
    onAdd(map, gl) {
      this.map = map; this.gl = gl;
      const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
      const p = this.program = gl.createProgram();
      gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(p);
      this.loc = Object.fromEntries(['a_xy', 'a_level', 'a_depth', 'a_kind'].map(n => [n, gl.getAttribLocation(p, n)]));
      this.uni = Object.fromEntries(['u_matrix', 'u_zscale', 'u_zoff', 'u_acc'].map(n => [n, gl.getUniformLocation(p, n)]));
      this.vbo = gl.createBuffer(); this.ibo = gl.createBuffer();
      this.uint32 = !!(gl.getExtension('OES_element_index_uint') || gl instanceof (window.WebGL2RenderingContext || Object));
    },
    setMesh(gl, mesh, date) {
      gl.bindBuffer(gl.ARRAY_BUFFER, this.vbo); gl.bufferData(gl.ARRAY_BUFFER, mesh.verts, gl.STATIC_DRAW);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.ibo); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, mesh.index, gl.STATIC_DRAW);
      this.count = mesh.index.length; this.date = date; this.map.triggerRepaint();
    },
    render(gl, a, b) {
      if (!this.count || !state.water3d) return;
      const isMatrix = x => x && typeof x.length === 'number' && x.length === 16;
      const m = isMatrix(a) ? a : (a?.defaultProjectionData?.mainMatrix || a?.modelViewProjectionMatrix || b?.modelViewProjectionMatrix);
      const [ox, oy] = state.water3d.origin;
      const T = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, ox, oy, 0, 1]; // translate by the float64 origin on the CPU
      const exag = this.map.getTerrain?.()?.exaggeration ?? state.exag;
      const perMeter = maplibregl.MercatorCoordinate.fromLngLat(this.map.getCenter(), 1).z; // terrain uses centre latitude
      const camElev = this.map.transform?.elevation || 0; // terrain matrix subtracts this; the custom-layer matrix does not
      gl.useProgram(this.program);
      gl.uniformMatrix4fv(this.uni.u_matrix, false, new Float32Array(mat4Mul(Array.from(m), T)));
      gl.uniform1f(this.uni.u_zscale, exag * perMeter);
      gl.uniform1f(this.uni.u_zoff, (WATER_LIFT_M * exag - camElev) * perMeter);
      gl.uniform1f(this.uni.u_acc, Number(state.water3d.dem_accuracy_m) || 2); // depth coloured only beyond the DEM error
      gl.bindBuffer(gl.ARRAY_BUFFER, this.vbo); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.ibo);
      const F = 4, stride = 5 * F;
      gl.enableVertexAttribArray(this.loc.a_xy); gl.vertexAttribPointer(this.loc.a_xy, 2, gl.FLOAT, false, stride, 0);
      gl.enableVertexAttribArray(this.loc.a_level); gl.vertexAttribPointer(this.loc.a_level, 1, gl.FLOAT, false, stride, 2 * F);
      gl.enableVertexAttribArray(this.loc.a_depth); gl.vertexAttribPointer(this.loc.a_depth, 1, gl.FLOAT, false, stride, 3 * F);
      gl.enableVertexAttribArray(this.loc.a_kind); gl.vertexAttribPointer(this.loc.a_kind, 1, gl.FLOAT, false, stride, 4 * F);
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.depthMask(false); // translucent: test against terrain depth, don't occlude itself
      gl.drawElements(gl.TRIANGLES, this.count, gl.UNSIGNED_INT, 0);
      gl.depthMask(true);
    },
    onRemove(map, gl) { gl.deleteBuffer(this.vbo); gl.deleteBuffer(this.ibo); gl.deleteProgram(this.program); },
  };
  return layer;
}
/* ---------------- 3D vegetation ---------------- */
// Tree blocks from measured canopy height (orion/nisar/vegetation.py): Meta/WRI 1 m canopy height aggregated to
// ~35-70 m cells, standing on the bare-earth terrain. Block height = canopy top height, colour = tree cover. Where
// an independent map (UMD GLAD, GEDI-calibrated) disagrees on height beyond the stated errors, only the forest
// extent is drawn (flat), never a disputed height. Vertex: float32 [dx, dy, z_m, tree_height_m, cover, shade].
async function loadVegetation(aoi, generation) {
  state.veg = null; state.vegMesh = null;
  let idx = null;
  try { idx = await getJSON(areaPath('vegetation', aoi)); } catch { idx = null; }
  if (generation !== state.generation) return;
  state.veg = idx && idx.bin_url ? idx : null;
  renderView3d(); updateVegetation();
}
const vegActive = () => !!(state.view3d && state.terrain && state.veg && state.vegOn);
function vegLayer() {
  const VS = `
    attribute vec2 a_xy; attribute float a_z; attribute float a_h; attribute float a_cover; attribute float a_shade;
    uniform mat4 u_matrix; uniform float u_zscale; uniform float u_zoff;
    varying float v_h; varying float v_cover; varying float v_shade;
    void main() {
      v_h = a_h; v_cover = a_cover; v_shade = a_shade;
      gl_Position = u_matrix * vec4(a_xy, a_z * u_zscale + u_zoff, 1.0);
    }`;
  const FS = `
    precision mediump float;
    varying float v_h; varying float v_cover; varying float v_shade;
    void main() {
      float t = clamp((v_h - 5.0) / 25.0, 0.0, 1.0);             // 5 m -> 30 m+: young/low -> tall forest
      vec3 low = vec3(0.64, 0.75, 0.47), tall = vec3(0.16, 0.36, 0.20);
      vec3 col = mix(low, tall, t);
      if (v_h < 0.5) col = vec3(0.38, 0.58, 0.33);                // extent only (height not shown)
      float a = 0.35 + 0.55 * clamp(v_cover, 0.0, 1.0);           // sparse cover -> more see-through
      gl_FragColor = vec4(col * v_shade * a, a);
    }`;
  return {
    id: 'vegetation3d', type: 'custom', renderingMode: '3d', count: 0,
    onAdd(map, gl) {
      this.map = map; this.gl = gl;
      const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
      const p = this.program = gl.createProgram();
      gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(p);
      this.loc = Object.fromEntries(['a_xy', 'a_z', 'a_h', 'a_cover', 'a_shade'].map(n => [n, gl.getAttribLocation(p, n)]));
      this.uni = Object.fromEntries(['u_matrix', 'u_zscale', 'u_zoff'].map(n => [n, gl.getUniformLocation(p, n)]));
      this.vbo = gl.createBuffer(); this.ibo = gl.createBuffer();
    },
    setMesh(mesh) {
      const gl = this.gl;
      gl.bindBuffer(gl.ARRAY_BUFFER, this.vbo); gl.bufferData(gl.ARRAY_BUFFER, mesh.verts, gl.STATIC_DRAW);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.ibo); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, mesh.index, gl.STATIC_DRAW);
      this.count = mesh.index.length; this.map.triggerRepaint();
    },
    render(gl, a, b) {
      if (!this.count || !state.veg) return;
      const isMatrix = x => x && typeof x.length === 'number' && x.length === 16;
      const m = isMatrix(a) ? a : (a?.defaultProjectionData?.mainMatrix || a?.modelViewProjectionMatrix || b?.modelViewProjectionMatrix);
      const [ox, oy] = state.veg.origin;
      const T = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, ox, oy, 0, 1];
      const exag = this.map.getTerrain?.()?.exaggeration ?? state.exag;
      const perMeter = maplibregl.MercatorCoordinate.fromLngLat(this.map.getCenter(), 1).z;
      const camElev = this.map.transform?.elevation || 0;
      gl.useProgram(this.program);
      gl.uniformMatrix4fv(this.uni.u_matrix, false, new Float32Array(mat4Mul(Array.from(m), T)));
      gl.uniform1f(this.uni.u_zscale, exag * perMeter);
      gl.uniform1f(this.uni.u_zoff, (0.8 * exag - camElev) * perMeter); // < 1 m lift: no z-fighting with the ground
      gl.bindBuffer(gl.ARRAY_BUFFER, this.vbo); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.ibo);
      const F = 4, stride = 6 * F;
      [['a_xy', 2, 0], ['a_z', 1, 2], ['a_h', 1, 3], ['a_cover', 1, 4], ['a_shade', 1, 5]].forEach(([n, size, off]) => {
        gl.enableVertexAttribArray(this.loc[n]); gl.vertexAttribPointer(this.loc[n], size, gl.FLOAT, false, stride, off * F);
      });
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL);
      gl.drawElements(gl.TRIANGLES, this.count, gl.UNSIGNED_INT, 0);
    },
    onRemove(map, gl) { gl.deleteBuffer(this.vbo); gl.deleteBuffer(this.ibo); gl.deleteProgram(this.program); },
  };
}
async function updateVegetation() {
  const map = state.map; if (!state.ready || !map) return;
  const on = vegActive(), existing = map.getLayer('vegetation3d');
  renderVegLegend();
  if (!on) { if (existing) map.removeLayer('vegetation3d'); return; }
  if (existing) return;
  const layer = vegLayer();
  map.addLayer(layer, map.getLayer('water3d') ? 'water3d' : undefined); // water draws over the trees
  const generation = state.generation;
  try {
    if (!state.vegMesh) {
      const v = state.veg;
      state.vegMesh = fetch(v.bin_url).then(r => { if (!r.ok) throw new Error(`trees ${r.status}`); return r.arrayBuffer(); })
        .then(buf => ({ verts: new Float32Array(buf, 0, v.vertices * 6), index: new Uint32Array(buf, v.vertices * 24, v.indices) }));
    }
    const mesh = await state.vegMesh;
    if (generation !== state.generation || !map.getLayer('vegetation3d')) return;
    layer.setMesh(mesh);
  } catch (error) { toast('warn', `Trees could not load: ${error.message}`, [], 'veg'); }
}
function renderVegLegend() {
  const el = $('veg-legend'); if (!el) return;
  const on = vegActive(); el.hidden = !on; if (!on) return;
  const v = state.veg, cc = v.cross_check || {}, hs = v.heights_shown;
  el.replaceChildren(
    h('div', { class: 'w3-row' }, h('span', { class: `w3-sw ${hs ? 'veg-sw' : 'veg-flat'}` }),
      h('span', {}, hs ? `Trees · block height = canopy top (${fmt(v.height_m?.p10, 0)}–${fmt(v.height_m?.p90, 0)} m), darker = taller, denser = more cover`
        : 'Forest extent (tree cover ≥ ' + Math.round(100 * v.min_cover) + '%) · heights not shown'),
      h('span', { class: 'mono fine' }, `${fmt(v.drawn_km2, 0)} km²`)),
    h('div', { class: 'fine' }, hs
      ? `${v.source.split(' (')[0]}, imagery ${v.imagery_epoch.replace('Maxar imagery, ', '')}, ${Math.round(v.cell_m)} m cells on bare-earth ${v.ground}. Independent check (UMD GLAD, NASA GEDI-calibrated): median difference ${fmt(cc.meta_minus_glad_median_m, 1)} m.`
      : `Tree heights are disputed here: ${v.source.split(' (')[0]} puts the median forest top at ${fmt(cc.meta_height_median_m, 0)} m, UMD GLAD (calibrated with NASA GEDI lidar) at ${fmt(cc.glad_height_median_m, 0)} m. Until NASA GEDI lidar settles it, only the forest's extent is drawn, flat on the ground.`),
    h('div', { class: 'fine dim' }, 'Compare with the NISAR HV layer: forest canopy scatters L-band radar back in the cross-polarised (HV) channel, so forest shows bright in HV.'));
}
async function updateWater3d() {
  const map = state.map; if (!state.ready || !map) return;
  const on = water3dActive();
  const existing = map.getLayer('water3d') ? map.__water3d : null;
  if (!on) { if (existing) { map.removeLayer('water3d'); map.__water3d = null; } renderWater3dLegend(); return; }
  if (!existing) { map.__water3d = water3dLayer(); map.addLayer(map.__water3d); }
  renderWater3dLegend();
  const date = state.date, generation = state.generation;
  if (map.__water3d.date === date) return;
  try {
    const mesh = await water3dMesh(date);
    if (generation !== state.generation || state.date !== date || !map.__water3d || !map.getLayer('water3d')) return;
    map.__water3d.setMesh(map.__water3d.gl, mesh, date);
  } catch (error) { toast('warn', `3D water could not load: ${error.message}`, [], 'water3d'); }
}
/** What SWOT measured for this pass, in plain words, with the method one click away. */
function swotNote(sw, acc) {
  const when = new Date(sw.time_utc), days = Math.abs(sw.gap_days);
  const rel = sw.gap_days === 0 ? 'the same day' : `${days} day${days === 1 ? '' : 's'} ${sw.gap_days > 0 ? 'after' : 'before'} this pass`;
  const dd = sw.new_water_depth, fe = sw.fwdet_level_error_m, pct = v => `${Math.round(100 * v)}%`;
  return h('div', { class: 'w3-swot' },
    h('div', { class: 'fine' }, h('b', {}, 'Water level: NASA SWOT'), ` (measured ${fmtShort(when.toISOString().slice(0, 10))}, ${rel}) over ${pct(sw.new_water_covered_share)} of the flood, ±${fmt(sw.uncert_median_m, 2)} m.`,
      dd ? ` Where measured: median depth ${fmt(Math.max(0, dd.percentiles_m.p50), 1)} m, ${pct(dd.share_deeper_than_accuracy)} deeper than ${acc} m, 1 in 20 points deeper than ${fmt(dd.percentiles_m.p95, 1)} m.` : ''),
    h('details', { class: 'w3-why' },
      h('summary', {}, 'How is depth measured?'),
      h('p', {}, `NISAR shows where the water is. NASA's SWOT satellite measures how high its surface is (radar interferometry, ~0.1–0.25 m per 100 m cell, same height datum as the terrain). Depth = SWOT water height − bare-ground height (FABDEM). The ground height is the weaker of the two (±${acc} m), so only depths beyond ${acc} m are coloured; shallower water is one pale sheet.`),
      sw.gap_days ? h('p', {}, `SWOT flew ${rel}. The flood was ${sw.gap_days > 0 ? 'already falling, so water at the radar pass was probably at least this deep' : 'still changing; levels may differ'}. Only flood pixels that SWOT also saw as water are measured; the rest keep the shoreline estimate.`) : null,
      fe ? h('p', {}, `Check on our shoreline method (FwDET) against SWOT: it was off by ${fmt(fe.median, 2)} m on median, half of all points within ${fmt(fe.p25, 1)} to ${fmt(fe.p75, 1)} m (${fe.n.toLocaleString()} points).`) : null,
      dd ? h('p', {}, `${pct(dd.share_below_ground)} of measured points put the water surface below the mapped ground, the ground model's error showing; those are drawn as 0 m.`) : null));
}
function renderWater3dLegend() {
  const el = $('water3d-legend'), on = water3dActive();
  el.hidden = !on; if (!on) return;
  const d = state.water3d.dates[state.date], k = d.area_km2_by_kind || {};
  const row = (sw, label, value) => h('div', { class: 'w3-row' }, h('span', { class: `w3-sw ${sw}` }), h('span', {}, label), h('span', { class: 'mono fine' }, `${fmt(value, 2)} km²`));
  // Collapsible to one line so the legend never hides the map it explains (remembered per browser).
  let min = false; try { min = !!localStorage.getItem('nisar.w3min'); } catch { /* ignore */ }
  el.classList.toggle('min', min);
  const head = h('button', { type: 'button', class: 'w3-head', 'aria-expanded': String(!min), title: min ? 'Show the 3D water legend' : 'Minimise this legend',
    onclick: () => { try { localStorage.setItem('nisar.w3min', min ? '' : '1'); } catch { /* ignore */ } renderWater3dLegend(); } },
    h('span', { class: 'eyebrow' }, `3D water · ${fmtShort(state.date)}`),
    min ? h('span', { class: 'mono w3-sum' }, `river ${fmt(k.permanent, 1)} · new ${fmt(k.new, 1)} km²`) : null,
    h('span', { class: 'w3-toggle' }, min ? 'Show legend' : 'Minimise',
      svgEl('svg', { class: 'chev', width: 12, height: 12, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', 'stroke-width': 2.4, 'aria-hidden': 'true' },
        svgEl('path', { d: min ? 'M6 9l6 6 6-6' : 'M6 15l6-6 6 6' }))));
  if (min) { el.replaceChildren(head); return; }
  const acc = state.water3d.dem_accuracy_m, sw = d.swot, swd = sw?.new_water_depth;
  const newRows = swd ? [
    row('w3-unres', `Flood water under ${acc} m deep, or not measured by SWOT (depth within the ±${acc} m ground error)`, Math.max(0, (k.new || 0) - swd.area_km2_deeper_than_accuracy)),
    row('w3-new', `Flood water deeper than ${acc} m · shade ${acc} → ${acc + 3} m+ (SWOT level − bare ground)`, swd.area_km2_deeper_than_accuracy),
  ] : [d.new_water_depth && !d.new_water_depth.resolved
    ? row('w3-unres', `New / flood water · depth not resolvable here (under the ±${acc} m elevation error)`, k.new)
    : row('w3-new', `New water · shade = depth beyond the ±${acc} m error (${acc} → ${acc + 3} m+)`, k.new)];
  el.replaceChildren(
    head,
    row('w3-perm', sw ? 'Permanent river surface (height measured by SWOT where covered; depth not measured)' : 'Permanent lake / river surface (depth not measured)', k.permanent),
    ...newRows,
    row('w3-snow', 'On mapped snow / ice: may be wet snow', k.snow),
    h('div', { class: 'w3-row' }, h('span', { class: 'w3-sw w3-shadow' }), h('span', {}, 'Dark on a slope: likely radar shadow, not water'),
      h('span', { class: 'mono fine' }, isNum(state.summary?.dark_on_slope_km2?.[state.date]) ? `${fmt(state.summary.dark_on_slope_km2[state.date], 2)} km²` : '')),
    h('div', { class: 'fine' }, `Still water can't rest on slopes over ${SHADOW_SLOPE_DEG}°, so dark pixels there are radar shadow (hidden from the sideways-looking radar), not water. `,
      h('button', { type: 'button', class: 'linkish', onclick: openShadowWhy }, 'Why?')),
    sw ? swotNote(sw, acc) : d.new_water_depth && !d.new_water_depth.resolved ? h('details', { class: 'w3-why' },
      h('summary', {}, 'Why no depth colours?'),
      h('p', {}, `Depth = water level (height of the flood's shoreline) minus the ground, both from the elevation model. On this pass, `,
        `${Math.round(100 * d.new_water_depth.share_below_accuracy)}% of the flood comes out shallower than the model's ±${state.water3d.dem_accuracy_m} m accuracy `,
        `(95% under ${fmt(d.new_water_depth.p95_m, 1)} m), so the differences can't be told apart from the model's own error. Rather than paint noise as depth, the flood is drawn as one sheet resting on the ground.`),
      h('p', {}, state.water3d.swot
        ? `No NASA SWOT water-level measurement lies within ${state.water3d.swot.max_gap_days} days of this pass, so there is nothing independent to measure depth against. Passes with SWOT (look for "Water level: NASA SWOT") show depth.`
        : 'It could be genuinely shallow water spreading over paddy fields, or deeper water this method cannot see. An independent water-level measurement (NASA SWOT) would settle it.'))
      : d.new_water_depth ? h('div', { class: 'mono fine' }, `New water depth: median ${fmt(d.new_water_depth.median_m, 1)} m · 95% under ${fmt(d.new_water_depth.p95_m, 1)} m`) : null,
    h('div', { class: 'mono fine' }, `Heights: ${state.water3d.dem} (±${state.water3d.dem_accuracy_m} m relative)${state.exag > 1 ? ` · shown ${state.exag}× taller` : ''}`));
}

$('veg-toggle').addEventListener('click', () => { state.vegOn = !state.vegOn; renderView3d(); updateVegetation(); });
$('v3d-on').addEventListener('click', () => setView3d(true));
$('v3d-off').addEventListener('click', () => setView3d(false));
$('exag').addEventListener('input', event => {
  state.exag = Number(event.target.value) || 1; renderView3d(); renderWater3dLegend();
  if (state.view3d && state.terrain) for (const map of [state.map, state.compareMap]) map.setTerrain({ source: 'terrain-dem', exaggeration: state.exag });
});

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
  $('compare-window-note').replaceChildren(...(days ? [h('span', {}, `${fmtShort(a)} → ${fmtShort(b)} · ${days} days. ${caveat}`), ...(spans ? [h('span', { class: 'gap-warn' }, '⚠ This window spans a data gap.')] : [])] : []));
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
  const peak = s.water_rules === false ? null : peakWater(s); // dark is mostly not water here: headline what changed
  if (!peak) { const head = storyHeadline(s, placeOf(aoi)); if (head) nodes.push(head); }
  if (peak) {
    nodes.push(h('div', {}, h('div', { class: 'peak-label' }, 'Peak open water'),
      h('div', { class: 'peak' }, h('span', { class: 'num' }, fmt(peak.value, peak.value >= 100 ? 0 : 1)), h('span', { class: 'unit' }, 'km²'), h('span', { class: 'badge b-est', style: 'margin-left:4px' }, 'Estimate')),
      h('div', { class: 'peak-sub' }, 'on ', h('span', { class: 'mono' }, fmtDate(peak.date)),
        peak.ratio ? [' · ', h('span', { class: 'mono' }, `${peak.ratio.toFixed(1)}×`), ` the ${fmtShort(peak.first)} level`] : null),
      isNum(s.dark_on_slope_km2?.[peak.date]) ? h('div', { class: 'peak-sub shadow-line' },
        `Excludes ${fmt(s.dark_on_slope_km2[peak.date], s.dark_on_slope_km2[peak.date] < 1 ? 2 : 1)} km² of dark ground on steep slopes (likely radar shadow) · `,
        h('button', { type: 'button', class: 'linkish', onclick: openShadowWhy }, 'Why?')) : null));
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
    if (state.terrain) { // exact GLO-30 value from the server, not the exaggerated/interpolated mesh height
      getJSON(areaPath(`terrain/point?lon=${encodeURIComponent(lon)}&lat=${encodeURIComponent(lat)}`, aoi)).then(p => {
        if (request === state.pointGeneration && isNum(p?.elevation_m)) $('spot-status').textContent += ` · ${fmt(p.elevation_m, 0)} m elevation (GLO-30)`;
      }).catch(() => {});
    }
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
const CP_IMG = { s2_before: 'Sentinel-2 · before', s2_after: 'Sentinel-2 · after', radar_before: 'NISAR · before', radar_after: 'NISAR · after' };
/** Real images of one check point box (built by scripts/nisar_build_checkpoints.py): Sentinel-2 before/after on top,
  * NISAR before/after below, same box, plus both measurements and the optical verdict. null when not built. */
function cpVisual(aoi, c) {
  const imgs = c.images && typeof c.images === 'object' ? c.images : null;
  if (!imgs) return null;
  const fire = c.kind === 'burn', layer = String(c.radar?.layer || 'hh').toUpperCase();
  const fig = key => validDate(imgs[key]) ? h('figure', { class: 'cpv-fig' },
    h('img', { src: `${BASE}/${encodeURIComponent(aoi.name)}/checkpoints/${encodeURIComponent(c.id)}/${key}.png`, alt: `${CP_IMG[key]} ${fmtDate(imgs[key])}`, loading: 'lazy' }),
    h('figcaption', { class: 'mono' }, `${key.startsWith('s2') ? (fire ? 'S2 SWIR' : 'S2') : `NISAR ${layer}`} · ${fmtDate(imgs[key])}`)) : h('figure', { class: 'cpv-fig cpv-none' }, h('span', { class: 'mono fine' }, 'no clear scene'));
  const ov = c.optical_verdict, ob = ov ? checkpointBadge(ov) : null;
  return h('div', { class: 'cpv' },
    h('div', { class: 'cpv-grid' }, ['s2_before', 's2_after', 'radar_before', 'radar_after'].map(fig)),
    h('div', { class: 'cpv-lines' },
      checkpointRadarLine(c) ? h('div', {}, h('span', { class: 'cpv-k mono' }, 'RADAR'), h('span', {}, checkpointRadarLine(c))) : null,
      checkpointOpticalLine(c) ? h('div', {}, h('span', { class: 'cpv-k mono' }, 'OPTICAL'), h('span', {}, checkpointOpticalLine(c))) : null,
      ob ? h('div', {}, h('span', { class: 'cpv-k mono' }, 'OPTICAL VERDICT'), h('span', {}, h('span', { class: `badge ${ob.cls}` }, ob.text), ' ', c.optical_label || '')) : null),
    h('p', { class: 'fine dim' }, fire ? 'Sentinel-2 false colour (SWIR, NIR, red): healthy forest is green, fresh burn scar is red-brown. '
      : c.kind === 'melt' ? 'Sentinel-2 true colour. An optical satellite cannot see whether snow is wet; it sees the surface darken only where snow gives way to bare ice, so “not confirmed” here means the surface stayed white, not that it was not melting. '
      : 'Sentinel-2 true colour. ',
      'Sentinel-2 is an optical satellite (a different satellite): it needs clear skies, NISAR does not. Each pair uses the clearest scene before and after.'));
}
const CP_NOTE = 'Candidate from preview images — use these views to see whether the app’s own water/change logic finds it. If the spot chart shows the drop but the water/change layers don’t, it’s an app-logic issue; if the chart shows no drop, it’s a data issue.';
const CP_NOTE_AUTO = 'Picked automatically: the boxes where NISAR’s change for this event is densest. The optical check is independent: if Sentinel-2 sees the same change, two very different sensors agree; if it does not, the radar may be seeing something optical can’t (wetness, roughness, under-canopy change) or a false alarm.';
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
/** Side-by-side of the check point's radar pair, on the layer that shows its kind of change. */
function cpShowPair(c) {
  const { date_a: a, date_b: b } = c.radar;
  const layer = c.kind === 'burn' && layerAvailable('burn') ? 'burn' : c.kind === 'melt' && layerAvailable('melt') ? 'melt'
    : c.kind === 'drying' && layerAvailable('water') ? 'water' : c.radar.layer;
  if (!state.dates.includes(a) || !state.dates.includes(b)) { toast('warn', `${fmtDate(a)} or ${fmtDate(b)} is not a pass in this dataset.`); return; }
  setLayer(layer);
  if (layer === 'burn' || layer === 'melt') { if (state.comparing) toggleCompare(false); selectDate(b); return; } // already "vs a reference"
  toggleCompare(true, { left: a, right: b, layer });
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
    cpVisual(state.aoi, c),
    facts.length ? h('div', { class: 'cp-facts' }, facts.map(([k, v]) => h('div', {}, h('span', { class: 'k' }, k), h('span', { class: 'mono' }, v)))) : null,
    typeof ev.note === 'string' && ev.note ? h('p', { class: 'cp-text' }, ev.note) : null,
    checkpointRealCheckLine(c) ? h('p', { class: 'cp-text' }, h('strong', {}, checkpointRealCheckLine(c))) : null,
    h('div', { class: 'cp-actions' },
      dates ? btn(`Water: ${fmtShort(dates[0])} vs ${fmtShort(dates[1])}`, () => cpShowWater(c), waterWhy, waterWhy, true)
        : c.radar ? btn(`${CODES[c.kind === 'burn' && layerAvailable('burn') ? 'burn' : c.kind === 'melt' && layerAvailable('melt') ? 'melt' : c.kind === 'drying' && layerAvailable('water') ? 'water' : c.radar.layer] || 'HH'}: ${fmtShort(c.radar.date_a)} vs ${fmtShort(c.radar.date_b)}`, () => cpShowPair(c), false, '', true) : null,
      btn(change ? `Change ${fmtShort(change[0])}→${fmtShort(change[1])}` : 'Change layer', () => cpShowChange(c), changeWhy, changeWhy),
      btn('Spot chart at point', () => cpOpenSpot(c), false, '')),
    changeNote ? h('p', { class: `cp-text${/not /.test(changeNote) ? ' gap-warn' : ''}` }, changeNote) : null,
    c.expect ? h('p', { class: 'cp-text' }, h('strong', {}, 'Expect: '), c.expect) : null,
    c.recoveryDate ? h('p', { class: 'cp-text' }, h('strong', {}, 'Recovery check: '), `${fmtDate(c.recoveryDate)}${state.dates.includes(c.recoveryDate) ? ' (a pass here; step to it on the timeline)' : ' (not a pass in this dataset)'}`) : null,
    typeof c.source === 'string' && c.source ? h('p', { class: 'cp-text dim' }, h('strong', {}, 'Source: '), c.source) : null,
    h('div', { id: 'cp-verdict', class: 'cp-verdict', role: 'status' }),
    h('p', { class: 'cp-text cp-note' }, c.images && !c.waterDates ? CP_NOTE_AUTO : CP_NOTE));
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
function setRightCollapsed(on) {
  body.classList.toggle('right-collapsed', on); $('open-right').hidden = !on;
  try { localStorage.setItem('nisar.rightCollapsed', on ? '1' : ''); } catch { /* storage blocked: fine */ }
  for (const map of [state.map, state.compareMap]) map?.resize?.();
}
$('collapse-right').addEventListener('click', () => setRightCollapsed(true));
$('open-right').addEventListener('click', () => setRightCollapsed(false));
try { if (localStorage.getItem('nisar.rightCollapsed')) setRightCollapsed(true); } catch { /* ignore */ }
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
  loadTerrain(aoi, generation); loadWater3d(aoi, generation); loadVegetation(aoi, generation);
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
const nextFrame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
async function goDance(name, date, layer = 'hh') {
  showTab('dance');
  await nextFrame(); // let showTab's map.resize() run first: it cancels a fly-to started before it (map stayed put)
  if (state.aoi?.name !== name) await selectArea(name);
  if (date) selectDate(date); // date first: a per-date layer has no tiles on some passes (e.g. burn on its baseline)
  setLayer(layerAvailable(layer) ? layer : 'hh'); setOutlines(layer === 'hh');
}
/** Story -> Dance for one flood check point: same as "Explore in Dance", then selects that check point (map box,
  * check card) on its later water date and opens the spot chart at its pin, so the claim can be checked directly. */
async function goCheckpoint(name, id) {
  showTab('dance');
  await nextFrame();
  if (state.aoi?.name !== name) await selectArea(name);
  const c = cpById(id);
  if (!c) return;
  const later = c.waterDates?.[1] || c.radar?.date_b;
  if (later && state.dates.includes(later)) selectDate(later);
  setLayer(c.kind === 'burn' && layerAvailable('burn') ? 'burn' : c.kind === 'melt' && layerAvailable('melt') ? 'melt'
    : c.kind === 'drying' && layerAvailable('water') ? 'water' : c.radar?.layer === 'hv' ? 'hv' : 'hh'); setOutlines(false);
  selectCheckpoint(c.id);
  cpOpenSpot(c);
}
/** Story -> Dance with the map already in 3D (only where this area has terrain; otherwise plain Dance). */
async function go3d(name, date, layer) {
  await goDance(name, date, layer);
  for (let i = 0; i < 40 && !state.terrain; i++) await new Promise(r => setTimeout(r, 150));
  if (state.terrain) setView3d(true);
}
const tileImgs = (aoi, layer, date) => {
  // Real tiles for one pass, framed on the AOI bbox (tiles outside the data return 204 and stay empty).
  const t = Array.isArray(aoi.bbox) && aoi.bbox.length === 4 && aoi.bbox.every(Number.isFinite) ? tilesForBbox(aoi.bbox) : null;
  if (!t || !validDate(date)) return null;
  const svg = svgEl('svg', { viewBox: t.view.join(' '), preserveAspectRatio: 'xMidYMid slice', width: '100%', height: '100%', role: 'img',
    'aria-label': `${CODES[layer] || layer} radar of ${titleCase(aoi.name)} on ${fmtDate(date)}` });
  for (const tl of t.tiles) {
    const img = svgEl('image', { x: tl.px, y: tl.py, width: 256.6, height: 256.6, preserveAspectRatio: 'none' });
    // Deferred to idle time so the actively-viewed AOI's own tiles win the race for the tile server.
    const href = `${BASE}/${encodeURIComponent(aoi.name)}/tiles/${layer}/${encodeURIComponent(date)}/${t.z}/${tl.x}/${tl.y}.png`;
    const setHref = () => img.setAttribute('href', href);
    if (window.requestIdleCallback) requestIdleCallback(setHref, { timeout: 2000 }); else setTimeout(setHref, 300);
    svg.append(img);
  }
  return svg;
};
/** Before/after swipe of two real passes. Built once per (pair, layer); drag or arrow keys move the divider. */
function storySwipe(aoi, [a, b], layer) {
  const before = tileImgs(aoi, layer, a), after = tileImgs(aoi, layer, b);
  if (!before || !after) return h('div', { class: 'thumb' });
  const top = h('div', { class: 'sw-top' }, after);
  const line = h('div', { class: 'sw-line' });
  const set = v => { top.style.clipPath = `inset(0 0 0 ${v}%)`; line.style.left = `${v}%`; };
  const range = h('input', { type: 'range', min: 0, max: 100, value: 50, class: 'sw-range', 'aria-label': `Swipe between ${fmtDate(a)} and ${fmtDate(b)}`,
    oninput: e => set(e.target.value) });
  set(50);
  return h('div', { class: 'thumb story-swipe' }, before, top, line, range,
    h('span', { class: 'lbl mono' }, `BEFORE · ${fmtDate(a)}`),
    h('span', { class: 'lbl lbl-r mono' }, `AFTER · ${fmtDate(b)}`),
    h('span', { class: 'sw-hint mono' }, `◀ ${CODES[layer]} · DRAG ▶`));
}
/** Small real-data chart: the headline series per pass (water or HV-drop area), or brighter/darker area per window. */
function storySeriesChart(summary, kind, event, color, override = null) {
  const W = 520, H = 150, L = 38, R = 10, T = 14, B = 26;
  const dates = [...new Set([...(summary?.dates || []), ...Object.keys(override?.series || {})])].filter(validDate).sort();
  if (dates.length < 2) return null;
  const x0 = dayNum(dates[0]), x1 = dayNum(dates.at(-1));
  const X = d => L + (dayNum(d) - x0) / Math.max(1, x1 - x0) * (W - L - R);
  const kids = [];
  const txt = (x, y, s, anchor = 'middle', fill = '#8B95A7') => svgEl('text', { x, y, 'font-size': 10, fill, 'text-anchor': anchor, 'font-family': 'JetBrains Mono, monospace' }, s);
  let title;
  if (kind === 'flood' || kind === 'fire' || kind === 'drying' || kind === 'melt') {
    const series = override?.series || (kind === 'fire' ? summary.burn_km2 : kind === 'melt' ? summary.melt_km2 : summary.water_km2);
    const pts = dates.filter(d => isNum(series?.[d])).map(d => [d, series[d]]);
    if (kind === 'fire' && summary.provenance?.burn_base_date) pts.unshift([summary.provenance.burn_base_date, 0]);
    if (pts.length < 2) return null;
    const max = Math.max(...pts.map(p => p[1])) || 1, Y = v => T + (1 - v / max) * (H - T - B);
    title = override?.title || (kind === 'fire' ? `HV-drop area, km² vs ${fmtShort(pts[0][0])} (estimate)`
      : kind === 'melt' ? 'Wet (melting) snow, km² per pass (estimate)' : 'Open water, km² (estimate) per pass');
    kids.push(svgEl('line', { x1: L, x2: W - R, y1: Y(0), y2: Y(0), stroke: '#4C566A' }), txt(L - 6, Y(max) + 4, fmt(max, max >= 100 ? 0 : 1), 'end'), txt(L - 6, Y(0) + 4, '0', 'end'));
    const path = pts.map(([d, v], i) => `${i ? 'L' : 'M'}${X(d).toFixed(1)} ${Y(v).toFixed(1)}`).join(' ');
    kids.push(svgEl('path', { d: `${path} L${X(pts.at(-1)[0])} ${Y(0)} L${X(pts[0][0])} ${Y(0)} Z`, fill: color, opacity: 0.18 }),
      svgEl('path', { d: path, fill: 'none', stroke: color, 'stroke-width': 2 }),
      ...pts.map(([d, v]) => svgEl('circle', { cx: X(d), cy: Y(v), r: 3, fill: color }, svgEl('title', {}, `${fmtDate(d)}: ${fmt(v, 2)} km²`))));
  } else {
    const ch = (summary.changes || []).filter(c => isNum(c.inc_km2) && isNum(c.dec_km2));
    if (!ch.length) return null;
    const max = Math.max(...ch.map(c => Math.max(c.inc_km2, c.dec_km2))) || 1, mid = T + (H - T - B) / 2, Y = v => v / max * (H - T - B) / 2;
    title = 'Area that got brighter ▲ / darker ▼ in each window, km²';
    kids.push(svgEl('line', { x1: L, x2: W - R, y1: mid, y2: mid, stroke: '#4C566A' }), txt(L - 6, mid - Y(max) + 4, fmt(max, 0), 'end'), txt(L - 6, mid + Y(max) + 4, fmt(max, 0), 'end'));
    for (const c of ch) {
      const xa = X(c.date_a) + 2, w = Math.max(3, X(c.date_b) - X(c.date_a) - 4);
      kids.push(svgEl('rect', { x: xa, y: mid - Y(c.inc_km2), width: w, height: Y(c.inc_km2), fill: '#EBCB8B', opacity: 0.85 }, svgEl('title', {}, `${fmtDate(c.date_a)} → ${fmtDate(c.date_b)}: ${fmt(c.inc_km2, 1)} km² brighter`)),
        svgEl('rect', { x: xa, y: mid, width: w, height: Y(c.dec_km2), fill: '#5E81AC', opacity: 0.85 }, svgEl('title', {}, `${fmtDate(c.date_a)} → ${fmtDate(c.date_b)}: ${fmt(c.dec_km2, 1)} km² darker`)));
    }
  }
  if (validDate(event) && event >= dates[0] && event <= dates.at(-1)) {
    kids.push(svgEl('line', { x1: X(event), x2: X(event), y1: T - 4, y2: H - B, stroke: '#D08770', 'stroke-dasharray': '3 3' }),
      X(event) > W * 0.7 ? txt(X(event) - 4, T + 2, `reported ${fmtShort(event)}`, 'end', '#D08770') : txt(X(event) + 4, T + 2, `reported ${fmtShort(event)}`, 'start', '#D08770'));
  }
  const ticks = []; // keep first and last, drop any tick closer than 48 px to the one before (labels would overlap)
  for (const d of dates) if (!ticks.length || X(d) - X(ticks.at(-1)) >= 60) ticks.push(d);
  if (ticks.at(-1) !== dates.at(-1)) { if (X(dates.at(-1)) - X(ticks.at(-1)) < 60 && ticks.length > 1) ticks.pop(); ticks.push(dates.at(-1)); }
  for (const d of ticks) kids.push(txt(X(d), H - 8, fmtShort(d), d === dates[0] ? 'start' : d === dates.at(-1) ? 'end' : 'middle'), svgEl('line', { x1: X(d), x2: X(d), y1: H - B, y2: H - B + 4, stroke: '#4C566A' }));
  return h('figure', { class: 'story-chart' }, h('figcaption', { class: 'mono fine' }, title),
    svgEl('svg', { viewBox: `0 0 ${W} ${H}`, width: '100%', role: 'img', 'aria-label': title }, kids));
}
/** Changed area by proposed driver, grouped so people (farming) stand apart from water, forest loss and the rest. */
function driverBar(summary, { compact = false } = {}) {
  const g = driverGroupsOf(summary?.driver_km2, DRIVER_GROUPS);
  if (!g.total) return null;
  const seg = (d, v) => h('i', { style: `flex:${v};background:${safeColor(DRIVERS[d] || '#4C566A')}`, title: `${d}: ${fmt(v, 1)} km²` });
  const bar = h('div', { class: 'drv-bar' }, g.groups.flatMap(x => x.parts.map(([d, v]) => seg(d, v))),
    g.uncertain ? h('i', { class: 'drv-unc', style: `flex:${g.uncertain}`, title: `uncertain: ${fmt(g.uncertain, 1)} km²` }) : null);
  if (compact) return bar;
  const share = v => `${Math.round(100 * v / g.total)}%`;
  return h('div', { class: 'drivers' },
    h('div', { class: 'eyebrow' }, 'Why it changed · proposed drivers'),
    bar,
    h('div', { class: 'drv-legend' },
      g.groups.map(x => h('div', { class: `drv-row${x.key === 'people' ? ' people' : ''}` },
        h('span', { class: 'drv-k' }, x.label), h('span', { class: 'drv-v mono' }, `${fmt(x.km2, x.km2 >= 10 ? 0 : 1)} km² · ${share(x.km2)}`),
        h('span', { class: 'drv-p' }, x.parts.map(([d, v]) => h('span', {}, h('b', { style: `background:${safeColor(DRIVERS[d] || '#4C566A')}` }), `${d} ${fmt(v, 1)}`))))),
      g.uncertain ? h('div', { class: 'drv-row' }, h('span', { class: 'drv-k' }, 'Uncertain'), h('span', { class: 'drv-v mono' }, `${fmt(g.uncertain, 0)} km² · ${share(g.uncertain)}`),
        h('span', { class: 'drv-p dim' }, 'no physical rule fit confidently, so no cause is claimed')) : null),
    h('p', { class: 'fine dim' }, 'Area summed over every 12-day window, so the same ground can count more than once. Drivers are hypotheses from physical rules (which channel changed, on which land cover), not confirmed causes.'));
}
/** Different frequency, same ground: NISAR L-band HV vs Sentinel-1 C-band VH over the same forest, same window. */
function cbandBlock(c) {
  if (!c || !isNum(c.l_hv_median_db_burn) || !isNum(c.c_vh_median_db_burn)) return null;
  const max = Math.max(3, ...[c.l_hv_median_db_burn, c.c_vh_median_db_burn, c.l_hv_median_db_forest, c.c_vh_median_db_forest].filter(isNum).map(Math.abs));
  const row = (label, sub, v, color) => h('div', { class: 'cb-row' }, h('div', {}, h('div', { class: 'cb-k' }, label), h('div', { class: 'mono fine' }, sub)),
    h('div', { class: 'cb-track' }, h('i', { style: `width:${Math.min(100, 100 * Math.abs(v) / max)}%;background:${color}` })), h('span', { class: 'mono cb-v' }, fmtDeltaDb(v)));
  const [l0, l1] = c.l_band.dates, [c0, c1] = c.c_band.dates;
  const share = v => `${Math.round(100 * v)}%`;
  return h('div', { class: 'cband' },
    h('div', { class: 'eyebrow' }, 'Different frequency, same ground'),
    h('p', { class: 'cb-lede' }, `Where NISAR says forest lost its echo (${fmt(c.burn_km2, 1)} km²), did a different satellite, on a different wavelength, see it too? Median change in the cross-polarised echo:`),
    row('L-band HV · NISAR', `24 cm · ${fmtShort(l0)} → ${fmtShort(l1)}`, c.l_hv_median_db_burn, '#BF616A'),
    row('C-band VH · Sentinel-1', `5.6 cm · a different satellite · ${fmtShort(c0)} → ${fmtShort(c1)}`, c.c_vh_median_db_burn, '#88C0D0'),
    isNum(c.c_vh_drop_share_burn) && isNum(c.c_vh_drop_share_forest) ? claimNode({ kind: 'measured',
      text: `Sentinel-1 also lost at least 3 dB on ${share(c.c_vh_drop_share_burn)} of these pixels, against ${share(c.c_vh_drop_share_forest)} on the rest of the forest (L ${fmtDeltaDb(c.l_hv_median_db_forest)}, C ${fmtDeltaDb(c.c_vh_median_db_forest)} there): two independent radars agree this ground changed.` }) : null,
    h('p', { class: 'mono fine' }, 'These pixels were picked by the L-band drop, so the L-band bar is large partly by construction; the fair test is whether C-band agrees.'),
    Math.abs(c.c_vh_median_db_burn) < Math.abs(c.l_hv_median_db_burn) && claimNode({ kind: 'hypothesis', text: 'C-band dropped less than L-band here. That fits the physics (the 24 cm wave scatters from branches and trunks, the 5.6 cm wave mostly from needles at the canopy top), but the selection above inflates the gap, so it is a hint, not a measurement.' }));
}
/** The whole fire, NISAR vs Sentinel-2 (scripts/nisar_fire_compare.py): images, overlap, severity, and an honest
  * reading of where the two disagree. null until the comparison is built. */
function fireBlock(aoi, f) {
  if (!f || !isNum(f.both_km2) || !isNum(f.optical_km2) || !isNum(f.radar_km2)) return null;
  const src = k => `${BASE}/${encodeURIComponent(aoi.name)}/fire-compare/${k}.png`;
  const fig = (k, cap) => h('figure', { class: 'fire-fig' }, h('img', { src: src(k), alt: cap, loading: 'lazy' }), h('figcaption', { class: 'mono' }, cap));
  const sev = f.dnbr_classes_km2 || {}, sevTotal = Object.values(sev).filter(isNum).reduce((a, b) => a + b, 0);
  const SEV = [['low', '#EBCB8B'], ['moderate-low', '#D08770'], ['moderate-high', '#BF616A'], ['high', '#7A3B47']];
  const lg = f.legend || {};
  return h('div', { class: 'fire-cmp' },
    h('div', { class: 'eyebrow' }, 'The whole fire · NISAR radar vs Sentinel-2 optical'),
    h('div', { class: 'fire-figs' },
      fig('s2_before', `SENTINEL-2 · ${fmtDate(f.s2?.before)} · BEFORE`),
      fig('s2_after', `SENTINEL-2 · ${fmtDate(f.s2?.after)} · AFTER`),
      fig('agreement', `AGREEMENT · NISAR ${fmtShort(f.nisar?.base)} → ${fmtShort(f.nisar?.date)}`)),
    h('div', { class: 'fire-key mono fine' },
      h('span', {}, h('b', { style: `background:${safeColor(lg.both || '#BF616A')}` }), `both see burn · ${fmt(f.both_km2)} km²`),
      h('span', {}, h('b', { style: `background:${safeColor(lg.radar || '#EBCB8B')}` }), `NISAR only · ${fmt(f.radar_km2 - f.both_km2)} km²`),
      h('span', {}, h('b', { style: `background:${safeColor(lg.optical || '#5E81AC')}` }), `Sentinel-2 only · ${fmt(f.optical_km2 - f.both_km2)} km²`)),
    sevTotal ? h('div', { class: 'fire-sev' }, h('div', { class: 'mono fine' }, `Sentinel-2 burn severity on forest (dNBR, USGS classes) · ${fmt(sevTotal, 0)} km²`),
      h('div', { class: 'drv-bar' }, SEV.filter(([k]) => sev[k] > 0).map(([k, c]) => h('i', { style: `flex:${sev[k]};background:${c}`, title: `${k}: ${fmt(sev[k])} km²` }))),
      h('div', { class: 'fire-key mono fine' }, SEV.map(([k, c]) => h('span', {}, h('b', { style: `background:${c}` }), `${k} ${fmt(sev[k] || 0, 0)}`)))) : null,
    claimNode({ kind: 'measured', text: `Of the ${fmt(f.radar_km2)} km² of forest where NISAR’s HV echo fell by ≥3 dB, Sentinel-2 independently marks ${fmt(f.radar_confirmed_pct, 0)}% as burned (dNBR ≥ 0.27). Sentinel-2 marks ${fmt(f.optical_km2)} km² of forest burned in total; NISAR’s rule flags ${fmt(f.optical_caught_pct, 0)}% of it.` }),
    f.optical_caught_pct < 50 ? claimNode({ kind: 'hypothesis', text: 'NISAR’s ≥3 dB rule is strict on purpose (it keeps false alarms down), so it catches the canopy that was lost outright and misses much of the ground fire under standing trees, where needles scorch and turn red-brown for the camera but trunks and branches still scatter L-band. A looser radar threshold, or HV texture, would catch more at the cost of more false alarms.' }) : null,
    f.radar_km2 - f.both_km2 > 0 ? claimNode({ kind: 'hypothesis', text: `Where only NISAR sees loss (${fmt(f.radar_km2 - f.both_km2)} km²), the radar baseline is ${fmtShort(f.nisar?.base)} but the optical one is ${fmtShort(f.s2?.before)}, so some may be earlier change; the rest could be drying soil and litter, which also lowers HV, or real branch loss that optical rates below "moderate".` }) : null,
    h('p', { class: 'fine dim' }, `${fmt(f.forest_km2, 0)} km² of forest compared, cloud-free in both scenes and inside the NISAR swath, on a ~${f.grid_m} m grid. Forest = ESA WorldCover trees/shrub. Sentinel-2 is a different satellite (optical).`,
      Array.isArray(f.crop_bbox) && Array.isArray(aoi.bbox) && aoi.bbox.some((v, i) => Math.abs(v - f.crop_bbox[i]) < 0.002)
        ? ' The burn runs past the edge of this study area, so the totals cover only the part inside it.' : ''));
}
/** Headline number for a chapter, chosen by what actually happened there (a wildfire is not headlined by "water"). */
function storyHeadline(summary, place) {
  const box = (label, value, unit, sub, extra) => h('div', { class: 'ch-peak' },
    h('div', {}, h('div', { class: 'peak-label' }, label), h('div', { class: 'peak' }, h('span', { class: 'num' }, value), h('span', { class: 'unit' }, unit))),
    h('div', { style: 'display:flex;flex-direction:column;align-items:flex-start;gap:6px' }, h('span', { class: 'badge b-est' }, 'Estimate'),
      h('span', { class: 'mono fine', style: 'font-size:12px' }, sub)), extra);
  const big = v => fmt(v, v >= 100 ? 0 : 1);
  if (place?.kind === 'flood') {
    const p = peakWater(summary); if (!p) return null;
    const fv = peakOf(summary.fv_km2);
    return box('Peak open water', big(p.value), 'km²', `ON ${fmtDate(p.date)}${p.ratio ? ` · ${p.ratio.toFixed(1)}× ${fmtShort(p.first)}` : ''}`,
      fv?.value ? h('div', { class: 'peak-2' }, h('div', { class: 'peak-label' }, '+ flooded vegetation'), h('div', { class: 'mono' }, `${fmt(fv.value, 1)} km² · ${fmtShort(fv.date)}`)) : null);
  }
  if (place?.kind === 'drying') {
    const src = summary.water_rules === false ? opticalSeries(state.storyOptical[summary.aoi]) : summary.water_km2;
    const w = Object.entries(src || {}).filter(([d, v]) => validDate(d) && isNum(v)).sort();
    if (w.length < 2) return null;
    const low = w.reduce((m, x) => (x[1] < m[1] ? x : m)), [d0, v0] = w[0];
    return box(summary.water_rules === false ? 'Lake water lost · Sentinel-2' : 'Open water lost', big(Math.max(0, v0 - low[1])), 'km²', `${fmtShort(d0)} ${fmt(v0, 0)} KM² → ${fmtDate(low[0])} ${fmt(low[1], 1)} KM²`);
  }
  if (place?.kind === 'melt') {
    const p = peakOf(summary.melt_km2); if (!p) return null;
    return box('Peak wet (melting) snow', big(p.value), 'km²', `ON ${fmtDate(p.date)} · VS DRY WINTER SNOW`);
  }
  if (place?.kind === 'fire') {
    const p = peakOf(summary.burn_km2); if (!p) return null;
    const loss = summary.driver_km2?.['biomass loss'];
    return box('Forest echo lost (HV drop)', big(p.value), 'km²', `BY ${fmtDate(p.date)} · VS ${fmtShort(summary.provenance?.burn_base_date)}`,
      isNum(loss) && loss > 0 ? h('div', { class: 'peak-2' }, h('div', { class: 'peak-label' }, 'change regions labelled'), h('div', { class: 'mono' }, `${fmt(loss, 1)} km² biomass loss`)) : null);
  }
  const c = headlineChange(summary, place?.event); if (!c) return null;
  return box(place?.event && c.date_a < place.event && place.event <= c.date_b ? 'Surface changed across the event' : 'Largest change between two passes',
    big(c.inc_km2 + c.dec_km2), 'km²', `${fmtShort(c.date_a)} → ${fmtDate(c.date_b)} · ▲${fmt(c.inc_km2, 1)} ▼${fmt(c.dec_km2, 1)}`);
}
const opticalSeries = o => o?.series ? Object.fromEntries(Object.entries(o.series).map(([d, v]) => [d, v?.water_km2])) : null;
const placeOf = aoi => PLACES[aoi.name] || null;
/** Static skeleton of one chapter; the parts that depend on the summary are filled by updateChapter(). */
function buildChapter(aoi, i) {
  const dates = [...new Set(aoi.dates.filter(validDate))].sort(), place = placeOf(aoi);
  const color = safeColor(place?.color || '#88C0D0');
  const refs = { aoi, dates, place, badge: h('span', { class: 'badge b-proc' }), media: h('div', { class: 'ch-media-slot' }), chart: h('div', {}),
    lede: h('p', { class: 'ch-lede' }), peak: h('div', {}), claims: h('div', { class: 'claims' }), drivers: h('div', {}), cband: h('div', {}), fire: h('div', {}), synthesis: h('div', {}), sites: h('div', {}),
    ctaBtn: h('button', { type: 'button', class: 'btn btn-p lg' }, 'Explore in Dance'), cta3d: h('button', { type: 'button', class: 'btn lg', hidden: true }, '3D terrain view'),
    ctaNote: h('span', { class: 'mono fine', style: 'font-size:11px' }), swipeKey: null };
  const list = (title, items, cls) => items?.length ? h('div', { class: `ch-list ${cls}` }, h('div', { class: 'eyebrow' }, title), h('ul', {}, items.map(t => h('li', {}, t)))) : null;
  refs.section = h('section', { class: 'chapter', id: `chapter-${aoi.name}`, style: `--ch:${color}`, 'aria-labelledby': `ch-${aoi.name}` },
    h('div', { class: 'rule-head' }, h('span', { class: 'num' }, String(i + 1).padStart(2, '0')), place ? h('span', { class: 'kind mono' }, place.label) : null, h('i'), refs.badge),
    h('div', { class: 'ch-head' },
      h('div', { class: 'mono ch-meta' }, `${place?.place || titleCase(aoi.name)} · ${trackLine(aoi).replace(' · 12-DAY', '')}`),
      h('h3', { id: `ch-${aoi.name}`, class: 'ch-title' }, place?.title || titleCase(aoi.name)),
      place?.why ? h('p', { class: 'ch-why' }, place.why) : null),
    h('article', {},
      h('div', { class: 'ch-media' }, refs.media, refs.chart,
        place?.radar ? h('div', { class: 'ch-radar' }, h('div', { class: 'eyebrow' }, 'What the radar sees here'), h('p', {}, place.radar)) : null),
      h('div', { class: 'ch-text' }, refs.lede, refs.peak, refs.claims, refs.drivers, refs.cband, refs.synthesis, refs.sites,
        list('What the radar cannot tell us here', place?.cantSee, 'cant'),
        place?.next ? h('div', { class: 'ch-next' }, h('span', { class: 'eyebrow' }, 'Next with NISAR'), h('p', {}, place.next)) : null,
        h('div', { class: 'ch-cta' }, refs.ctaBtn, refs.cta3d, refs.ctaNote))),
    refs.fire);
  return refs;
}
/** Refresh badge, swipe, chart, claims, drivers and CTA of a chapter from its summary and synthesis. */
function updateChapter(refs) {
  const { aoi, dates, place } = refs, summary = state.summaryCache.get(aoi.name);
  const failed = !summary && aoi.name === state.aoi?.name && state.summaryStatus === 'error';
  const tag = measuredTag(), prov = provenance(), kind = place?.kind;
  refs.badge.className = `badge ${summary ? 'b-ok' : failed ? 'b-err' : 'b-proc'}`;
  refs.badge.textContent = summary ? 'Ready' : failed ? 'Error' : 'Processing';
  const pair = storyPair(summary, place?.event, kind), layer = kind === 'fire' ? 'hv' : 'hh';
  const key = pair ? `${pair}|${layer}` : `last|${dates.at(-1)}`;
  if (key !== refs.swipeKey) { // tiles are requested only when the chosen pair changes
    refs.swipeKey = key;
    const thumb = pair ? storySwipe(aoi, pair, layer) : h('div', { class: 'thumb' }, tileImgs(aoi, 'hh', dates.at(-1)), h('span', { class: 'lbl mono' }, `HH · ${fmtDate(dates.at(-1))}`));
    if (!summary) thumb.append(h('div', { class: 'veil mono' }, failed ? 'FINDINGS FAILED TO LOAD' : 'RAW IMAGES READY · FINDINGS PENDING'));
    refs.media.replaceChildren(thumb);
  }
  if (kind === 'drying' && !(aoi.name in state.storyOptical)) { // Sentinel-2 lake water (scripts/nisar_optical_water.py)
    state.storyOptical[aoi.name] = null;
    getJSON(areaPath('optical-water', aoi)).then(o => { state.storyOptical[aoi.name] = o; updateChapter(refs); }, () => {});
  }
  const opt = kind === 'drying' && summary?.water_rules === false ? opticalSeries(state.storyOptical[aoi.name]) : null;
  refs.chart.replaceChildren(...[summary ? storySeriesChart(summary, kind, place?.event, safeColor(place?.color || '#88C0D0'),
    opt ? { series: opt, title: 'Lake water from Sentinel-2 (a different satellite), km², clearest scene each month' } : null) : null].filter(Boolean));
  const s = dates.length === 1 ? '' : 'es';
  const what = prov === 'real' ? `NISAR L-band pass${s}` : prov === 'synthetic' ? `synthetic radar-like pass${s} (demo data, not NISAR observations)` : `pass${s} (source unverified)`;
  const nAnalysed = summary?.dates?.length;
  refs.lede.textContent = `${dates.length} ${what} from ${fmtDate(dates[0])} to ${fmtDate(dates.at(-1))}${nAnalysed && nAnalysed < dates.length ? `; ${nAnalysed} of them share one grid and are analysed together` : ''}.`;
  const claim = (cls, label, text) => h('div', { class: `claim ${cls}` }, h('span', { class: cls === 'c-meas' ? 'tag c8' : 'tag' }, label), h('span', {}, text));
  const claims = [];
  if (summary && kind === 'flood') {
    const st = storySteps(summary), peak = peakWater(summary);
    if (peak && st.before) claims.push(claim('c-meas', `● ${tag}`, `Estimated open water went from ${fmt(summary.water_km2[st.before])} km² on ${fmtShort(st.before)} to ${fmt(peak.value)} km² on ${fmtShort(peak.date)}${st.after ? `, and was ${fmt(summary.water_km2[st.after])} km² by ${fmtShort(st.after)}` : ''}.`));
  }
  if (summary && kind === 'drying') {
    const optical = summary.water_rules === false, src = optical ? opticalSeries(state.storyOptical[aoi.name]) : summary.water_km2;
    const w = Object.entries(src || {}).filter(([d, v]) => validDate(d) && isNum(v)).sort();
    if (w.length > 1) { const low = w.reduce((m, x) => (x[1] < m[1] ? x : m));
      claims.push(claim('c-meas', optical ? '● SENTINEL-2' : `● ${tag}`, `${optical ? 'Lake water seen by Sentinel-2 (a different satellite, clearest scene each month)' : 'Estimated open water'} went from ${fmt(w[0][1], 0)} km² on ${fmtShort(w[0][0])} to ${fmt(low[1], 0)} km² on ${fmtShort(low[0])}${low[0] !== w.at(-1)[0] ? `, and was ${fmt(w.at(-1)[1], 0)} km² by ${fmtShort(w.at(-1)[0])}` : ''}.`)); }
    if (optical) claims.push(claim('c-meas', `● ${tag}`, 'In NISAR the lake is bright on windy passes (waves scatter the pulse back) and dark on calm ones, and the dry salt crust is dark too, so radar alone cannot count the water here. The images still show the lake disappearing.'));
  }
  if (summary && kind === 'melt') {
    const m = Object.entries(summary.melt_km2 || {}).filter(([d, v]) => validDate(d) && isNum(v)).sort(), p = peakOf(summary.melt_km2);
    if (p && m.length) {
      const onset = m.find(([, v]) => v >= 0.1 * p.value), last = m.at(-1);
      claims.push(claim('c-meas', `● ${tag}`, `Wet snow covered ${fmt(p.value)} km² of the ice on ${fmtShort(p.date)}${onset && onset[0] < p.date ? `; it first passed a tenth of that on ${fmtShort(onset[0])}` : ''}, and was ${fmt(last[1])} km² by ${fmtShort(last[0])}${last[1] < 0.2 * p.value ? ', as the snow refroze' : ''}.`));
    }
  }
  const shadow = summary?.dark_on_slope_km2 && Object.values(summary.dark_on_slope_km2).filter(isNum);
  const water = summary?.water_km2 && Object.values(summary.water_km2).filter(isNum);
  if (shadow?.length && water?.length && kind !== 'fire') {
    const sd = shadow.reduce((a, b) => a + b, 0), wt = water.reduce((a, b) => a + b, 0);
    if (sd + wt > 0 && sd / (sd + wt) >= 0.25) claims.push(claim('c-meas', `● ${tag}`, `${Math.round(100 * sd / (sd + wt))}% of the radar-dark ground sits on slopes too steep for water to rest: likely radar shadow, so it is not counted as water.`));
  }
  if (summary && kind === 'fire' && pair) claims.push(claim('c-meas', `● ${tag}`, `Between ${fmtShort(summary.provenance?.burn_base_date)} and ${fmtShort(pair[1])}, about ${fmt(peakOf(summary.burn_km2)?.value, 1)} km² lost at least 3 dB of HV echo, the signature of branches and canopy disappearing.`));
  if (summary && isNum(summary.n_events)) claims.push(claim('c-meas', `● ${tag}`, `${fmt(summary.n_events, 0)} candidate change regions (≥ 1 ha) passed the brightness-change checks across the series.`));
  if (!summary) claims.push(h('div', { class: 'claim c-meas', style: 'opacity:.7' }, h('span', { class: 'tag c8' }, `● ${tag}`), h('span', { class: 'dim' }, failed ? 'Findings could not be loaded. Nothing measured is shown.' : 'Pending. Nothing measured is shown yet.')));
  for (const r of place?.reported || []) claims.push(h('div', { class: 'claim c-ext' }, h('span', { class: 'tag' }, '↗ REPORTED'), h('span', {}, `${r.text} `, h('a', { href: r.href, target: '_blank', rel: 'noopener' }, 'Source ↗'))));
  if (aoi.story && !place?.reported) claims.push(claim('c-ext', '↗ CONTEXT', aoi.story));
  refs.claims.replaceChildren(...claims);
  const head = summary ? storyHeadline(summary, place) : null;
  refs.peak.replaceChildren(...(head ? [head] : !summary ? [h('div', { class: 'ch-pending' }, h('div', {}, h('strong', {}, failed ? 'Findings could not be loaded' : 'Findings are still processing'), h('p', {}, 'We show no numbers until they are ready. You can already scrub the raw radar images.')))] : []));
  refs.peak.hidden = !refs.peak.childNodes.length;
  refs.drivers.replaceChildren(...[summary ? driverBar(summary) : null].filter(Boolean));
  const openDate = pair?.[1] || dates[0];
  const openLayer = kind === 'fire' && layerAvailableFor(summary, 'burn') ? 'burn' : kind === 'melt' && peakOf(summary?.melt_km2) ? 'melt'
    : kind === 'drying' ? 'water' : 'hh';
  refs.ctaBtn.onclick = () => goDance(aoi.name, openDate, openLayer);
  if (!(aoi.name in state.storyTerrain)) { // probe once per area: the 3D button shows only where terrain was built
    state.storyTerrain[aoi.name] = false;
    getJSON(areaPath('terrain', aoi)).then(t => { state.storyTerrain[aoi.name] = !!t?.tiles_url; refs.cta3d.hidden = !state.storyTerrain[aoi.name]; }, () => {});
  }
  refs.cta3d.hidden = !state.storyTerrain[aoi.name];
  if (!(aoi.name in state.storyCband)) { // optional L-band vs C-band comparison (scripts/nisar_cband_compare.py)
    state.storyCband[aoi.name] = null;
    getJSON(areaPath('cband', aoi)).then(c => { state.storyCband[aoi.name] = c; updateChapter(refs); }, () => {});
  }
  refs.cband.replaceChildren(...[cbandBlock(state.storyCband[aoi.name])].filter(Boolean));
  if (!(aoi.name in state.storyFire)) { // optional whole-fire comparison (scripts/nisar_fire_compare.py)
    state.storyFire[aoi.name] = null;
    getJSON(areaPath('fire-compare', aoi)).then(f => { state.storyFire[aoi.name] = f; updateChapter(refs); }, () => {});
  }
  refs.fire.replaceChildren(...[fireBlock(aoi, state.storyFire[aoi.name])].filter(Boolean));
  refs.cta3d.onclick = () => go3d(aoi.name, openDate, openLayer);
  refs.ctaNote.textContent = `OPENS AT ${fmtShort(openDate)} · ${CODES[openLayer]}`;
  // Check points (same list as the Dance tab): where NISAR's change is densest (or, for Gandak, curated flood
  // candidates), each with real Sentinel-2 images and measurements from before and after, so a reader can see
  // with their own eyes whether a second, optical satellite agrees. Never presented as confirmed by default.
  const cps = checkpointsOf(aoi);
  const counts = cps.reduce((m, c) => { const v = c.optical_verdict || c.status; m[v] = (m[v] || 0) + 1; return m; }, {});
  const cpCard = c => { const b = checkpointBadge(c.status), ev = checkpointEvidenceLine(c), rc = checkpointRealCheckLine(c);
    return h('div', { class: 'cp-story' },
      h('div', { class: 'cp-story-h' }, h('span', { class: 'cp-rank mono' }, String(c.rank)),
        h('div', {}, h('div', { class: 'cp-story-n' }, c.name), h('div', { class: 'mono fine' }, [c.country, /^\d/.test(c.name) ? null : `${c.point[1].toFixed(3)}, ${c.point[0].toFixed(3)}`].filter(Boolean).join(' · '))),
        h('span', { class: 'cp-story-b' }, c.realCheck ? h('span', { class: 'mono fine' }, 'RADAR PIN CHECK') : null, h('span', { class: `badge ${b.cls}` }, b.text))),
      cpVisual(aoi, c),
      rc ? h('p', { class: 'fine' }, rc) : null,
      ev ? h('p', { class: 'fine dim' }, `First look (preview images): ${ev}`) : null,
      h('button', { type: 'button', class: 'btn sm', onclick: () => goCheckpoint(aoi.name, c.id) }, 'Open this box on the map →')); };
  const tally = ['supported', 'partial', 'not_confirmed', 'unclear'].filter(k => counts[k]).map(k => `${counts[k]} ${checkpointBadge(k).text.toLowerCase()}`).join(' · ');
  refs.sites.replaceChildren(...(cps.length ? [h('div', { class: 'sites' },
    h('div', { class: 'eyebrow', style: 'margin-top:4px' }, `Check points · NISAR vs Sentinel-2${tally ? ` · Sentinel-2: ${tally}` : ''}`),
    h('div', { class: 'cp-story-grid' }, cps.slice(0, 2).map(cpCard)),
    cps.length > 2 ? fold(`sites-${aoi.name}`, `${cps.length - 2} more check points`, h('div', { class: 'cp-story-grid' }, cps.slice(2).map(cpCard)), 'open') : null)] : []));
  refs.sites.hidden = !cps.length;
  // Every significant region's full-season timeline added up across the AOI (same endpoint as the Dance tab's
  // "What happened here" card). Fetched once per AOI, cached in state.synth.
  const syn = state.synth[aoi.name];
  if (syn === undefined && summary) {
    state.synth[aoi.name] = null;
    getJSON(areaPath('synthesis', aoi))
      .then(d => { state.synth[aoi.name] = d; }, e => { state.synth[aoi.name] = { error: e.message }; })
      .then(() => updateChapter(refs));
  }
  const statements = (syn?.statements || []).filter(x => STORY_KIND[x?.kind] && typeof x.text === 'string').map(claimNode);
  refs.synthesis.replaceChildren(...(statements.length ? [fold(`syn-${aoi.name}`, `What the full season says · ${syn.n_regions} regions’ timelines added up`,
    h('div', { class: 'claims' }, statements), `${statements.length} statements`)] : []));
}
const layerAvailableFor = (summary, key) => key === 'burn' ? !!peakOf(summary?.burn_km2) : true;

/* Static Story sections (built once): radar primer, chapter nav, cross-area drivers, limits, next, sources. */
function primerDiagram(id) {
  const P = (d, o = {}) => svgEl('path', { d, fill: 'none', stroke: '#EBCB8B', 'stroke-width': 1.6, 'stroke-linecap': 'round', ...o });
  const ground = svgEl('rect', { x: 0, y: 92, width: 200, height: 28, fill: '#4C566A' });
  const sat = svgEl('g', {}, svgEl('rect', { x: 8, y: 6, width: 16, height: 9, rx: 2, fill: '#88C0D0' }), svgEl('rect', { x: 0, y: 8, width: 7, height: 5, fill: '#5E81AC' }), svgEl('rect', { x: 25, y: 8, width: 7, height: 5, fill: '#5E81AC' }));
  const tree = (x, crown = true, h0 = 40) => svgEl('g', {}, svgEl('line', { x1: x, y1: 92, x2: x, y2: 92 - h0, stroke: crown ? '#8B6F57' : '#2E3440', 'stroke-width': 3 }),
    crown ? svgEl('ellipse', { cx: x, cy: 92 - h0, rx: 13, ry: 16, fill: '#A3BE8C', opacity: 0.85 }) : svgEl('path', { d: `M${x} ${70} l-7 -8 M${x} ${64} l6 -7`, stroke: '#2E3440', 'stroke-width': 2 }));
  const back = (x, y, o = {}) => P(`M${x} ${y} L30 18`, { 'stroke-dasharray': '4 3', 'marker-end': 'url(#pa)', ...o });
  const defs = svgEl('defs', {}, svgEl('marker', { id: 'pa', viewBox: '0 0 6 6', refX: 5, refY: 3, markerWidth: 5, markerHeight: 5, orient: 'auto' }, svgEl('path', { d: 'M0 0 L6 3 L0 6 Z', fill: '#EBCB8B' })));
  const k = {
    mirror: [ground, svgEl('rect', { x: 50, y: 88, width: 120, height: 6, rx: 2, fill: '#5E81AC' }), P('M30 18 L100 89'), P('M100 89 L170 18', { 'marker-end': 'url(#pa)', opacity: 0.6 })],
    volume: [ground, tree(80), tree(108, true, 46), tree(136), P('M30 18 L104 52'), back(96, 50), P('M104 52 l8 6 l-6 6 l10 4', { opacity: 0.7 })],
    corner: [ground, svgEl('rect', { x: 40, y: 86, width: 150, height: 7, fill: '#5E81AC' }), tree(130, true, 46), tree(160), P('M30 18 L116 88'), P('M116 88 L128 76'), back(128, 74, { 'stroke-width': 2.4 })],
    burn: [ground, tree(80, false), tree(108, false, 46), tree(136, false), P('M30 18 L104 70'), back(98, 66, { opacity: 0.3 })],
    shadow: [svgEl('path', { d: 'M0 92 L80 92 L130 34 L148 92 L200 92 L200 120 L0 120 Z', fill: '#4C566A' }), svgEl('path', { d: 'M130 34 L148 92 L190 92 Z', fill: '#6E6378' }), P('M60 0 L130 34'), P('M130 34 L190 92', { opacity: 0.35 })],
    bands: [ground, svgEl('rect', { x: 0, y: 36, width: 200, height: 26, fill: '#A3BE8C', opacity: 0.35 }),
      P('M20 4 q4 -4 8 0 t8 0 t8 0 t8 0 t8 0 t8 0 t8 0', { stroke: '#88C0D0', transform: 'rotate(55 20 4)' }),
      svgEl('path', { d: 'M110 4 q10 -9 20 0 t20 0 t20 0 t20 0', fill: 'none', stroke: '#EBCB8B', 'stroke-width': 1.6, transform: 'rotate(65 110 4)' }),
      svgEl('text', { x: 6, y: 74, 'font-size': 9, fill: '#88C0D0', 'font-family': 'JetBrains Mono, monospace' }, 'C 5.6 cm'), svgEl('text', { x: 128, y: 108, 'font-size': 9, fill: '#EBCB8B', 'font-family': 'JetBrains Mono, monospace' }, 'L 24 cm')],
  }[id] || [];
  return svgEl('svg', { viewBox: '0 0 200 120', class: 'primer-svg', 'aria-hidden': 'true' }, defs, id === 'shadow' || id === 'bands' ? null : sat, ...k);
}
function renderStoryStatic() {
  if (state.storyStatic) return;
  state.storyStatic = true;
  $('primer-cards').replaceChildren(...PRIMER.map(p => h('div', { class: 'primer-card' }, primerDiagram(p.id),
    h('div', { class: 'primer-tag mono' }, p.tag), h('h4', {}, p.title), h('p', {}, p.text),
    p.layer ? h('span', { class: 'mono fine primer-layer' }, `→ ${CODES[p.layer]} layer`) : h('span', { class: 'mono fine primer-layer' }, 'ILLUSTRATION'))));
  $('limits-cards').replaceChildren(...LIMITS_ALL.map(x => h('div', { class: 'limit-card' }, h('h4', {}, x.t), h('p', {}, x.d))));
  $('next-intro').textContent = NEXT_INTRO;
  $('sources-list').replaceChildren(...SOURCES.map(s => h('a', { class: 'source', href: s.href, target: '_blank', rel: 'noopener' },
    h('span', { class: 'source-n' }, s.name, ' ↗'), h('span', { class: 'mono fine' }, s.who), h('span', { class: 'source-r' }, s.role))));
  $('story-team').hidden = !TEAM.text;
  if (TEAM.text) { $('team-title').textContent = TEAM.title || 'Why we made this'; $('team-text').textContent = TEAM.text; }
}
const orderedAois = list => [...list].sort((a, b) => {
  const k = Object.keys(PLACES), ia = k.indexOf(a.name), ib = k.indexOf(b.name);
  return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
});
function renderStoryCross(withData) {
  // Stats strip, chapter nav, the cross-area "natural or human" bars and the "next with NISAR" cards: all from
  // the same real summaries the chapters use.
  const sums = withData.map(a => state.summaryCache.get(a.name)).filter(Boolean);
  const passes = withData.reduce((n, a) => n + new Set(a.dates.filter(validDate)).size, 0);
  const regions = sums.reduce((n, s) => n + (isNum(s.n_events) ? s.n_events : 0), 0);
  const all = withData.flatMap(a => a.dates.filter(validDate)).sort();
  const stat = (v, k) => h('div', { class: 'stat' }, h('span', { class: 'stat-v' }, v), h('span', { class: 'stat-k mono' }, k));
  const continents = new Set(withData.map(a => placeOf(a)?.continent).filter(Boolean)).size;
  $('story-stats').replaceChildren(stat(String(withData.length), continents ? `PLACES, ${continents} CONTINENTS` : 'PLACES'), stat(String(passes), 'NISAR PASSES'),
    stat(sums.length ? fmt(regions, 0) : '—', 'CHANGE REGIONS'), stat('HH + HV', 'POLARISATIONS'), stat(all.length ? `${fmtShort(all[0]).slice(3)} ’${all[0].slice(2, 4)} → ${fmtShort(all.at(-1)).slice(3)} ’${all.at(-1).slice(2, 4)}` : '—', 'SPAN'));
  $('story-nav').replaceChildren(...withData.map((a, i) => { const p = placeOf(a);
    return h('a', { href: `#chapter-${a.name}`, class: 'nav-chip', style: `--ch:${safeColor(p?.color || '#88C0D0')}`,
      onclick: e => { e.preventDefault(); $(`chapter-${a.name}`)?.scrollIntoView({ behavior: reducedMotion.matches ? 'auto' : 'smooth', block: 'start' }); } },
    h('span', { class: 'mono' }, String(i + 1).padStart(2, '0')), h('b', {}), p?.label || titleCase(a.name)); }));
  $('drivers-rows').replaceChildren(...withData.map(a => { const s = state.summaryCache.get(a.name), g = driverGroupsOf(s?.driver_km2, DRIVER_GROUPS), p = placeOf(a);
    const people = g.groups.find(x => x.key === 'people');
    return h('div', { class: 'xdrv' }, h('div', { class: 'xdrv-h' }, h('span', {}, p?.label || titleCase(a.name)), h('span', { class: 'mono fine' }, titleCase(a.name))),
      s?.driver_km2 ? driverBar(s, { compact: true }) : h('div', { class: 'drv-bar empty' }),
      h('span', { class: 'mono fine' }, !s?.driver_km2 ? 'pending' : g.known ? `${Math.round(100 * g.known / g.total)}% explained${people ? ` · farming ${fmt(people.km2, 0)} km²` : ''}` : 'all uncertain')); }));
  $('drivers-key').replaceChildren(...Object.entries(DRIVERS).map(([d, c]) => h('span', {}, h('b', { class: d === 'uncertain' ? 'drv-unc' : null, style: d === 'uncertain' ? null : `background:${c}` }), d)));
  $('next-cards').replaceChildren(...withData.filter(a => placeOf(a)?.next).map(a => { const p = placeOf(a);
    return h('div', { class: 'next-card', style: `--ch:${safeColor(p.color)}` }, h('span', { class: 'mono fine' }, p.label.toUpperCase()), h('p', {}, p.next)); }));
}
function renderStory() {
  renderStoryStatic();
  const withData = orderedAois(state.aois.filter(a => (a.dates || []).some(validDate)));
  const later = state.aois.filter(a => !(a.dates || []).some(validDate));
  // Chapters (and their tile images) are built only when the set of areas/dates/bboxes changes; every other call
  // just refreshes badges and text.
  const key = JSON.stringify(withData.map(a => [a.name, [...new Set(a.dates.filter(validDate))].sort(), a.bbox]));
  if (key !== state.storyKey) {
    state.storyKey = key; state.storyRefs = new Map();
    withData.forEach((aoi, i) => state.storyRefs.set(aoi.name, buildChapter(aoi, i)));
    $('story-cards').replaceChildren(...[...state.storyRefs.values()].map(r => r.section));
  }
  for (const refs of state.storyRefs.values()) updateChapter(refs);
  renderStoryCross(withData);
  const cta = $('story-cta'); cta.hidden = !withData.length;
  if (withData.length) {
    cta.textContent = 'Start the story →';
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
