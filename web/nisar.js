// Generated with AI assistance (Antigravity) — reviewed by lane B / Person A
import { h, getJSON } from './common.js';
import { renderChart } from './chart.js';

const BASE = '/api/nisar';
const $ = id => document.getElementById(id);
const day = date => Date.parse(`${date}T00:00:00Z`) / 86400000;
const validDate = date => typeof date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(date) && Number.isFinite(day(date));
const fmt = (value, digits = 2) => typeof value === 'number' && Number.isFinite(value) ? value.toLocaleString(undefined, { maximumFractionDigits: digits }) : 'Unavailable';
const title = value => String(value).replaceAll('_', ' ');
const COLORS = {
  'flooding': '#4ba3ff', 'water receding': '#ffbb54', 'flooded vegetation': '#a5e65d',
  'biomass loss': '#ef718b', 'crop growth': '#48cbb3', 'harvest': '#d9a3ff',
  'surface disturbance': '#f07c48', 'uncertain': '#d0d5e0',
};
const state = {
  aois: [], layers: {}, aoi: null, dates: [], summary: null, availability: null, dataset: null, modeGaps: [],
  map: null, compareMap: null, ready: false, generation: 0, pointGeneration: 0,
  events: { type: 'FeatureCollection', features: [] }, series: null, timer: null, summaryCache: new Map()
};
const areaPath = (suffix, aoi = state.aoi) => `${BASE}/${encodeURIComponent(aoi.name)}/${suffix}`;

function showTab(name) {
  document.querySelectorAll('[data-screen]').forEach(el => { el.hidden = el.dataset.screen !== name; });
  document.querySelectorAll('[role="tab"]').forEach(el => el.setAttribute('aria-selected', String(el.dataset.tab === name)));
  if (name !== 'dance') pause();
  else requestAnimationFrame(() => { state.map?.resize(); state.compareMap?.resize(); });
}
document.querySelectorAll('[role="tab"]').forEach((el, i, tabs) => {
  el.addEventListener('click', () => showTab(el.dataset.tab));
  el.addEventListener('keydown', event => {
    if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
    event.preventDefault(); const next = tabs[(i + (event.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
    next.focus(); showTab(next.dataset.tab);
  });
});

function layerOptions(select) {
  select.replaceChildren();
  const avail = state.availability?.layers || {};
  for (const [label, keys] of [['Radar', ['hh', 'hv']], ['What changed', ['water', 'change']], ['Dances', ['moves']]]) {
    const group = h('optgroup', { label });
    for (const key of keys) {
      if (!state.layers[key]) continue;
      const info = state.layers[key];
      const lAvail = avail[key];
      let disabled = false;
      let titleText = info.title || key;
      let tooltip = info.explain || '';
      if (lAvail) {
        if (lAvail.available === false) {
          disabled = true;
          tooltip = lAvail.reason || 'Not available';
          titleText = `${titleText} (${lAvail.reason || 'unavailable'})`;
        } else if (lAvail.per_date && Array.isArray(lAvail.dates) && lAvail.dates.length === 0) {
          disabled = true;
          tooltip = lAvail.reason || 'No acquisitions available';
          titleText = `${titleText} (${lAvail.reason || 'no dates'})`;
        }
      }
      group.append(h('option', { value: key, disabled, title: tooltip }, titleText));
    }
    if (group.children.length) select.append(group);
  }
}

function legend() {
  const info = state.layers[$('layer').value];
  $('legend').replaceChildren();
  if (!info) return;
  $('legend').append(h('h2', {}, info.title), h('p', { class: 'dim' }, info.explain || ''),
    h('p', { class: 'mono' }, `Units: ${info.units || 'categorical'}`));
  const list = h('ul', { class: 'swatches' });
  for (const [value, color, label] of info.stops || []) {
    const swatch = h('span', { class: 'swatch', 'aria-hidden': 'true' });
    swatch.style.backgroundColor = /^#[\da-f]{3,8}$/i.test(color) ? color : '#999';
    list.append(h('li', {}, swatch, `${label ?? value}`));
  }
  $('legend').append(list);
}
function pause() { clearInterval(state.timer); state.timer = null; $('play').textContent = 'Play'; }
function allGaps() {
  const entries = [...state.modeGaps, ...(state.summary?.gaps || [])];
  const seen = new Set();
  return entries.filter(gap => {
    if (!Array.isArray(gap) || !validDate(gap[0]) || !validDate(gap[1])) return false;
    const key = JSON.stringify(gap); if (seen.has(key)) return false; seen.add(key); return true;
  });
}
function timeline() {
  const dates = state.dates;
  const slider = $('date-slider');
  $('date-track').replaceChildren(); $('gap-notes').replaceChildren();
  slider.disabled = !dates.length;
  // Playback works for raw dates even if summary is not yet built
  $('play').disabled = dates.length < 2;
  $('compare-date').replaceChildren(...dates.map(date => h('option', { value: date }, date)));
  if (!dates.length) {
    $('selected-date').textContent = 'No ingested dates yet'; $('date-first').textContent = ''; $('date-last').textContent = '';
    for (const [a, b, reason] of allGaps()) $('gap-notes').append(h('li', {}, `${a} → ${b}: ${reason}`));
    return;
  }
  const first = day(dates[0]), last = day(dates.at(-1));
  slider.min = first; slider.max = last === first ? first + 1 : last; slider.step = 1; slider.value = first;
  $('date-first').textContent = dates[0]; $('date-last').textContent = dates.at(-1);
  const pct = date => last === first ? 50 : 100 * (day(date) - first) / (last - first);
  const gaps = allGaps();
  dates.slice(1).forEach((date, i) => {
    if (day(date) - day(dates[i]) > 13) gaps.push([dates[i], date, 'No acquisitions between these visits']);
  });
  for (const [a, b, reason] of gaps) {
    $('gap-notes').append(h('li', {}, `${a} → ${b}: ${reason}`));
    if (day(b) < first || day(a) > last) continue;
    const gap = h('div', { class: 'acquisition-gap', title: `${reason}: ${a} → ${b}` });
    gap.style.left = `${Math.max(0, pct(a))}%`; gap.style.width = `${Math.max(0, Math.min(100, pct(b)) - Math.max(0, pct(a)))}%`;
    $('date-track').append(gap);
  }
  for (const date of dates) {
    const tick = h('button', { type: 'button', class: 'date-tick', title: date, 'aria-label': `Select ${date}`, onclick: () => { pause(); selectDate(date); } });
    tick.style.left = `${pct(date)}%`; $('date-track').append(tick);
  }
  $('compare-date').value = dates.at(-1);
}
function selectedDate() {
  const value = Number($('date-slider').value);
  return state.dates.reduce((best, date) => !best || Math.abs(day(date) - value) < Math.abs(day(best) - value) ? date : best, null);
}
function selectDate(date) {
  if (!state.dates.includes(date)) return;
  $('date-slider').value = day(date); $('date-slider').setAttribute('aria-valuetext', date);
  $('selected-date').textContent = date;
  document.querySelectorAll('.date-tick').forEach(el => el.classList.toggle('active', el.title === date));
  refreshMaps();
  if (state.series) renderChart($('series-chart'), state.series, { highlightDate: date });
}
$('date-slider').addEventListener('input', () => { pause(); selectDate(selectedDate()); });
$('play').addEventListener('click', () => {
  if (state.timer) { pause(); return; }
  if (state.dates.length < 2) return;
  $('play').textContent = 'Pause';
  state.timer = setInterval(() => selectDate(state.dates[(state.dates.indexOf(selectedDate()) + 1) % state.dates.length]), 1000);
});

function baseStyle() { return { version: 8, sources: {}, layers: [{ id: 'background', type: 'background', paint: { 'background-color': '#101820' } }] }; }
async function initMaps() {
  if (!window.maplibregl) throw new Error('The vendored map library did not load.');
  if (typeof maplibregl.supported === 'function' && !maplibregl.supported()) throw new Error('WebGL is unavailable. Enable hardware acceleration to view the radar map.');
  const initialCenter = [84.2, 27.3];
  state.map = new maplibregl.Map({ container: 'dance-map', style: baseStyle(), center: initialCenter, zoom: 7, attributionControl: false });
  state.compareMap = new maplibregl.Map({ container: 'compare-map', style: baseStyle(), center: initialCenter, zoom: 7, interactive: false, attributionControl: false });
  state.map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'bottom-right');
  const customAttr = state.dataset?.synthetic
    ? 'Synthetic demonstration · Intended source: NISAR (NASA / ISRO)'
    : 'NISAR · NASA / ISRO · ASF DAAC';
  state.map.addControl(new maplibregl.AttributionControl({ compact: true, customAttribution: customAttr }), 'bottom-left');
  state.map.on('move', () => state.compareMap.jumpTo({ center: state.map.getCenter(), zoom: state.map.getZoom(), bearing: state.map.getBearing(), pitch: state.map.getPitch() }));
  for (const map of [state.map, state.compareMap]) map.on('error', event => {
    const message = event.error?.message || 'Map layer could not be loaded';
    $('map-status').textContent = /404|not found/i.test(message) ? 'This layer/date is not available yet. Choose another layer or refresh.' : `Map: ${message}`;
  });
  state.map.on('click', event => {
    if (!state.aoi) return;
    const feature = $('show-events').checked && state.map.getLayer('events-fill') ? state.map.queryRenderedFeatures(event.point, { layers: ['events-fill', 'events-line', 'events-uncertain'] })[0] : null;
    if (feature) showEvent(feature);
    loadSpot(event.lngLat.lng, event.lngLat.lat);
  });
  await Promise.all([state.map, state.compareMap].map(map => new Promise(resolve => map.once('load', resolve))));
  state.ready = true; refreshMaps(); fitArea();
}
function fitArea() {
  const bbox = state.aoi?.bbox;
  if (state.ready && Array.isArray(bbox) && bbox.length === 4 && bbox.every(Number.isFinite)) {
    state.map.fitBounds([[bbox[0], bbox[1]], [bbox[2], bbox[3]]], { padding: 40, maxZoom: 12, duration: 600 });
  }
}
function raster(map, layer, date) {
  if (map.getLayer('radar')) map.removeLayer('radar');
  if (map.getSource('radar')) map.removeSource('radar');
  if (!date || !layer || !state.aoi) return;
  const lAvail = state.availability?.layers?.[layer];
  if (lAvail && lAvail.available === false) return;
  if (lAvail && lAvail.per_date && Array.isArray(lAvail.dates) && lAvail.dates.length > 0 && !lAvail.dates.includes(date)) return;
  const tiles = `${areaPath('tiles')}/${encodeURIComponent(layer)}/${encodeURIComponent(date)}/{z}/{x}/{y}.png`;
  map.addSource('radar', { type: 'raster', tiles: [tiles], tileSize: 256 });
  map.addLayer({ id: 'radar', type: 'raster', source: 'radar', paint: { 'raster-opacity': 1, 'raster-fade-duration': 0 } }, map.getLayer('events-fill') ? 'events-fill' : undefined);
}
function eventLayers() {
  const map = state.map;
  if (map.getSource('events')) { map.getSource('events').setData(state.events); return; }
  map.addSource('events', { type: 'geojson', data: state.events });
  const driver = ['coalesce', ['get', 'driver', ['get', 'explanation']], 'uncertain'];
  const match = ['match', driver, ...Object.entries(COLORS).flat(), COLORS.uncertain];
  const known = ['in', driver, ['literal', Object.keys(COLORS).filter(k => k !== 'uncertain')]];
  map.addLayer({ id: 'events-fill', type: 'fill', source: 'events', filter: known, paint: { 'fill-color': match, 'fill-opacity': 0.22 } });
  map.addLayer({ id: 'events-line', type: 'line', source: 'events', filter: known, paint: { 'line-color': match, 'line-width': 2 } });
  map.addLayer({ id: 'events-uncertain', type: 'line', source: 'events', filter: ['!', known], paint: { 'line-color': COLORS.uncertain, 'line-width': 2.5, 'line-dasharray': [2, 2] } });
}
function refreshMaps() {
  if (!state.ready) return;
  $('map-status').textContent = state.dates.length ? '' : 'No ingested radar dates available for this area.';
  raster(state.map, $('layer').value, selectedDate());
  raster(state.compareMap, $('compare-layer').value, $('compare-date').value);
  eventLayers(); toggleEvents();
  const label = (layer, date) => `${state.layers[layer]?.title || layer || 'Radar'} · ${date || 'no date'}${['change', 'moves'].includes(layer) ? ' · aggregate (not per-date)' : ''}`;
  $('map-label').textContent = label($('layer').value, selectedDate());
  $('compare-label').textContent = label($('compare-layer').value, $('compare-date').value);
}
function toggleEvents() {
  if (!state.ready) return;
  for (const id of ['events-fill', 'events-line', 'events-uncertain']) if (state.map.getLayer(id)) state.map.setLayoutProperty(id, 'visibility', $('show-events').checked ? 'visible' : 'none');
}
function swipe() {
  const enabled = $('compare-enabled').checked;
  const value = $('swipe').value;
  $('compare-map').hidden = !enabled; $('compare-label').hidden = !enabled; $('swipe-line').hidden = !enabled;
  $('swipe').disabled = !enabled;
  $('compare-map').style.clipPath = `inset(0 0 0 ${value}%)`;
  $('swipe-line').style.left = `${value}%`;
  if (enabled) state.compareMap?.resize();
}
$('swipe').addEventListener('input', swipe);
$('compare-enabled').addEventListener('change', swipe);
$('swipe-line').addEventListener('pointerdown', event => {
  event.preventDefault(); $('swipe-line').setPointerCapture(event.pointerId);
});
$('swipe-line').addEventListener('pointermove', event => {
  if (!$('swipe-line').hasPointerCapture(event.pointerId)) return;
  const rect = $('map-stage').getBoundingClientRect();
  $('swipe').value = Math.max(0, Math.min(100, (event.clientX - rect.left) / rect.width * 100)); swipe();
});
$('show-events').addEventListener('change', toggleEvents);
$('layer').addEventListener('change', () => { legend(); refreshMaps(); });
$('compare-layer').addEventListener('change', refreshMaps);
$('compare-date').addEventListener('change', refreshMaps);

function waterEntries(summary) { return Object.entries(summary?.water_km2 || {}).filter(([d, v]) => validDate(d) && typeof v === 'number' && Number.isFinite(v)).sort(([a], [b]) => a.localeCompare(b)); }
function peakFinding(summary) {
  const entries = waterEntries(summary);
  if (!entries.length) return `${fmt(summary.n_events, 0)} candidate change regions`;
  const peak = entries.reduce((best, item) => item[1] > best[1] ? item : best);
  return `Peak estimated water: ${fmt(peak[1])} km² on ${peak[0]}`;
}
function dashboard() {
  const panel = $('dashboard'); panel.replaceChildren(h('h2', {}, 'Area dashboard'));
  const summary = state.summary;
  if (!summary) {
    panel.append(
      h('p', { class: 'status' }, 'Surface change analysis has not yet been processed for this area.'),
      h('p', { class: 'dim fine-print' }, 'Raw HH / HV observations, timeline playback, and point inspections remain fully active above.')
    );
    return;
  }
  panel.append(h('p', { class: 'badge warn' }, 'Areas and proposed drivers are estimates'));
  if (summary.reason) panel.append(h('p', { class: 'status' }, summary.reason));
  const entries = waterEntries(summary), max = Math.max(0, ...entries.map(([, v]) => v));
  panel.append(h('h3', { class: 'sub' }, 'Estimated water area · km²'));
  if (!entries.length) panel.append(h('p', { class: 'dim' }, 'Water estimates unavailable.'));
  for (const [date, value] of entries) {
    const bar = h('span', { class: 'water-bar' }); bar.style.width = `${max ? value / max * 100 : 0}%`;
    panel.append(h('div', { class: `water-row${value === max ? ' peak-water' : ''}` },
      h('span', { class: 'mono' }, date), h('span', { class: 'water-bar-track' }, bar), h('span', {}, fmt(value))));
  }
  panel.append(h('p', {}, h('strong', {}, `${fmt(summary.n_events, 0)} candidate change regions`)));
  const geojsonA = h('a', { href: areaPath('events.geojson'), download: `${state.aoi.name}-events.geojson` }, 'Download changed areas (GeoJSON)');
  const versionTag = state.dataset?.dataset_version ? ` [v:${state.dataset.dataset_version.slice(0, 8)}]` : '';
  panel.append(geojsonA, h('span', { class: 'provenance-tag mono' }, `${state.dataset?.mode || 'active'}${versionTag}`));
  panel.append(h('h3', { class: 'sub' }, 'Dances · temporal pattern estimates'));
  const moves = Object.entries(summary.moves_pct || {}).filter(([, v]) => Number.isFinite(v) && v > 0);
  if (moves.length) panel.append(h('ul', { class: 'moves-list' }, moves.map(([key, value]) => h('li', {}, `${fmt(value, 1)}% ${key}`))));
  else panel.append(h('p', { class: 'dim' }, 'Pattern classification unavailable or no classified pixels.'));
  const changes = summary.changes || [];
  if (changes.length) {
    const list = h('details', {}, h('summary', {}, 'Brightness-change intervals'));
    for (const change of changes) list.append(h('p', { class: 'fine-print' }, `${change.date_a} → ${change.date_b}: brighter ${fmt(change.inc_km2)} km²; darker ${fmt(change.dec_km2)} km². These are not confirmed flood areas.`));
    panel.append(list);
  }
}
function showEvent(feature) {
  const props = feature.properties || {};
  let explanation = props.explanation;
  if (typeof explanation === 'string') { try { explanation = JSON.parse(explanation); } catch { explanation = null; } }
  explanation = explanation && typeof explanation === 'object' ? explanation : {};
  const confidence = typeof explanation.confidence === 'number' && Number.isFinite(explanation.confidence) ? Math.max(0, Math.min(1, explanation.confidence)) : null;
  const fill = h('span', { class: 'confidence-fill' }); fill.style.width = `${(confidence || 0) * 100}%`;
  const detail = $('event-detail');
  detail.replaceChildren(h('h3', {}, `Proposed driver: ${explanation.driver || 'uncertain'}`),
    h('p', {}, explanation.mechanism || 'No physical mechanism has been established.'),
    h('p', { class: 'mono' }, `${props.date_a || '?'} → ${props.date_b || '?'} · ${fmt(props.area_km2)} km²`),
    h('p', { class: 'mono' }, `Mean ΔHH ${fmt(props.d_hh)} dB · ΔHV ${fmt(props.d_hv)} dB`),
    h('p', {}, `Heuristic confidence: ${confidence === null ? 'unavailable' : `${fmt(confidence * 100, 0)}%`} (not a statistical probability)`),
    h('div', { class: 'confidence-track', role: 'meter', 'aria-label': 'Heuristic confidence', 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-valuenow': (confidence || 0) * 100 }, fill),
    h('ul', {}, (Array.isArray(explanation.because) ? explanation.because : []).map(reason => h('li', {}, reason))),
    h('div', { class: 'cant-tell' }, h('h3', {}, "What radar can't tell us here"), h('p', {}, explanation.cant_tell || 'The cause of a brightness change cannot be confirmed from radar brightness alone.')));
}
async function loadSpot(lon, lat) {
  const generation = state.generation, request = ++state.pointGeneration, aoi = state.aoi;
  state.series = null; $('spot-csv').hidden = true; $('series-chart').replaceChildren();
  $('spot-status').textContent = `Loading ${lon.toFixed(5)}, ${lat.toFixed(5)}…`;
  try {
    const series = await getJSON(areaPath(`series?lon=${encodeURIComponent(lon)}&lat=${encodeURIComponent(lat)}`, aoi));
    if (generation !== state.generation || request !== state.pointGeneration) return;
    state.series = series;
    const compNote = state.availability?.comparison_groups?.length > 1
      ? `Multiple observation cohorts (${state.availability.comparison_groups.length})`
      : undefined;
    renderChart($('series-chart'), series, { highlightDate: selectedDate(), comparisonNote: compNote });
    $('spot-status').textContent = `${lon.toFixed(5)}, ${lat.toFixed(5)} · HH / HV backscatter (dB)`;
    $('spot-csv').href = areaPath(`series.csv?lon=${encodeURIComponent(lon)}&lat=${encodeURIComponent(lat)}`, aoi);
    const modeSuffix = state.dataset?.mode === 'demo' ? 'demo' : 'export';
    $('spot-csv').setAttribute('download', `${aoi.name}-${modeSuffix}-spot.csv`);
    $('spot-csv').hidden = false;
  } catch (error) {
    if (generation !== state.generation || request !== state.pointGeneration) return;
    $('spot-status').textContent = error.status === 404 ? "Click was outside this area's data" : `Could not load this location: ${error.message}`;
  }
}

async function selectArea(name) {
  const aoi = state.aois.find(area => area.name === name); if (!aoi) return;
  pause(); const generation = ++state.generation; ++state.pointGeneration;
  state.aoi = aoi; $('aoi').value = name; state.summary = null; state.availability = null; state.series = null;
  state.events = { type: 'FeatureCollection', features: [] };
  state.dates = [...new Set((aoi.dates || []).filter(validDate))].sort();
  $('track-info').textContent = `Track / frame: ${aoi.track || 'not available'}`;
  $('area-status').textContent = 'Loading area details…'; $('spot-csv').hidden = true;
  $('series-chart').replaceChildren(); $('spot-status').textContent = 'Click the map to inspect HH / HV radar returns.';
  $('event-detail').replaceChildren(h('p', { class: 'dim' }, 'Click a coloured region for evidence and limitations.'));

  // First fetch availability to update dates and disable unavailable layers
  try {
    const avail = await getJSON(areaPath('availability', aoi));
    if (generation !== state.generation) return;
    state.availability = avail;
    if (Array.isArray(avail.raw_dates) && avail.raw_dates.length) {
      state.dates = [...new Set(avail.raw_dates.filter(validDate))].sort();
    }
  } catch {
    state.availability = null;
  }
  layerOptions($('layer'));
  layerOptions($('compare-layer'));
  timeline(); dashboard(); selectDate(state.dates[0]); refreshMaps(); fitArea();

  // Next fetch summary (optional: raw exploration is NEVER blocked if summary is missing)
  try {
    const summary = await getJSON(areaPath('summary', aoi));
    if (generation !== state.generation) return;
    state.summary = summary; state.summaryCache.set(name, summary);
    $('area-status').textContent = summary.reason || 'Processed observations loaded. Areas and explanations are estimates.';
    dashboard(); renderStory();
  } catch (error) {
    if (generation !== state.generation) return;
    state.summary = null;
    $('area-status').textContent = error.status === 404
      ? 'Raw radar observations ready. Surface change analysis has not yet been processed for this area.'
      : `Area status notice: ${error.message}`;
    dashboard();
  }

  // Next fetch events (optional)
  try {
    const events = await getJSON(areaPath('events', aoi));
    if (generation !== state.generation) return;
    state.events = events; if (state.ready) eventLayers();
  } catch {
    if (generation === state.generation) {
      state.events = { type: 'FeatureCollection', features: [] };
      if (state.ready) eventLayers();
    }
  }
}

function renderStory() {
  $('story-cards').replaceChildren(...state.aois.map(aoi => {
    const summary = state.summaryCache.get(aoi.name);
    const isSynthetic = state.dataset?.synthetic || state.dataset?.mode === 'demo';
    return h('article', { class: 'glass-panel story-card' },
      h('div', { class: 'row' },
        h('span', { class: 'mono dim' }, aoi.track || ''),
        isSynthetic ? h('span', { class: 'badge warn mono' }, 'Fictional demo scenario') : null
      ),
      h('h2', {}, title(aoi.name)), h('p', {}, aoi.story || 'Explore the available radar observations.'),
      summary ? h('p', { class: 'story-finding' }, peakFinding(summary)) : h('p', { class: 'dim' }, aoi.has_summary ? 'Finding not loaded yet.' : 'Processing in progress — observations may not be ready.'),
      h('button', { type: 'button', onclick: () => { showTab('dance'); selectArea(aoi.name); } }, 'Explore in Dance'));
  }));
}

async function loadDataset() {
  try {
    const dataset = await getJSON(`${BASE}/dataset`);
    state.dataset = dataset;
    const banner = $('demo-banner');
    if (dataset.synthetic || dataset.mode === 'demo') {
      if (banner) banner.hidden = false;
      $('app-status').textContent = `Demo (${dataset.dataset_id || 'synthetic'}) · v:${(dataset.dataset_version || '').slice(0, 8)}`;
    } else {
      if (banner) banner.hidden = true;
      $('app-status').textContent = `NISAR Real · v:${(dataset.dataset_version || '').slice(0, 8)}`;
    }
  } catch {
    state.dataset = { mode: 'unknown', synthetic: false };
    const banner = $('demo-banner');
    if (banner) banner.hidden = true;
    $('app-status').textContent = 'Unknown dataset provenance — verify connection';
  }
}

async function loadCatalog() {
  $('app-status').textContent = 'Loading area catalogue…';
  try {
    const aois = await getJSON(`${BASE}/aois`);
    state.aois = aois;
    $('aoi').replaceChildren(...aois.map(aoi => h('option', { value: aoi.name }, `${title(aoi.name)}${aoi.has_summary ? '' : ' · processing'}`)));
    renderStory();
    if (state.dataset?.mode === 'demo' || state.dataset?.synthetic) {
      $('app-status').textContent = `Demo (${state.dataset.dataset_id || 'synthetic'}) · ${aois.length} study area${aois.length === 1 ? '' : 's'}`;
    } else {
      $('app-status').textContent = `${aois.length} study area${aois.length === 1 ? '' : 's'} · NASA / ISRO radar`;
    }
    const chosen = aois.find(aoi => aoi.name === state.aoi?.name) || aois.find(aoi => aoi.has_summary) || aois[0];
    if (chosen) await selectArea(chosen.name);
    else { $('area-status').textContent = 'No study areas configured yet.'; $('map-status').textContent = 'No study areas configured yet.'; }
    await Promise.all(aois.filter(aoi => aoi.has_summary && !state.summaryCache.has(aoi.name)).map(async aoi => {
      try { state.summaryCache.set(aoi.name, await getJSON(areaPath('summary', aoi))); } catch { /* Ignore background unbuilt summary */ }
    }));
    renderStory();
  } catch (error) { $('app-status').textContent = `Catalogue unavailable: ${error.message}`; }
}

$('aoi').addEventListener('change', () => selectArea($('aoi').value));
$('refresh').addEventListener('click', async () => {
  $('refresh').disabled = true;
  try { state.summaryCache.clear(); await loadCatalog(); } finally { $('refresh').disabled = false; }
});
for (const [driver, color] of Object.entries(COLORS)) {
  const swatch = h('span', { class: `swatch${driver === 'uncertain' ? ' uncertain-swatch' : ''}` });
  if (driver !== 'uncertain') swatch.style.backgroundColor = color;
  $('driver-legend').append(h('span', { class: 'driver-item' }, swatch, driver));
}

async function start() {
  const maps = initMaps().catch(error => { $('map-status').textContent = error.message; });
  await loadDataset();
  try {
    state.layers = await getJSON(`${BASE}/layers`);
    layerOptions($('layer')); layerOptions($('compare-layer'));
    $('layer').value = state.layers.hh ? 'hh' : $('layer').value;
    $('compare-layer').value = $('layer').value; legend();
  } catch (error) { $('area-status').textContent = `Layer catalogue unavailable: ${error.message}`; }
  try { state.modeGaps = (await getJSON(`${BASE}/mode`)).gaps || []; timeline(); }
  catch (error) { $('gap-notes').append(h('li', {}, `Mission gap information unavailable: ${error.message}`)); }
  await loadCatalog(); await maps; swipe();
}
start().catch(error => { $('app-status').textContent = `Application could not start: ${error.message}`; });
window.addEventListener('pagehide', pause);
