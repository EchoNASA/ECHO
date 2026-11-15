// Generated with AI assistance (pi/GPT) — reviewed by lane B / pending human review
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = __dirname;

class Element {
  constructor(tag) { this.tagName = tag; this.children = []; this.attrs = {}; this.listeners = {}; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; }
  addEventListener(k, fn) { this.listeners[k] = fn; }
}
const documentStub = {
  createElement: tag => new Element(tag),
  createElementNS: (_, tag) => new Element(tag),
  createTextNode: text => ({ textContent: String(text) }),
};

async function modules() {
  global.document = documentStub;
  return { ...await import('./common.js'), ...await import('./chart.js') };
}

test('HTML replaces old app with exactly Dance / Story and local assets', () => {
  const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
  assert.deepEqual([...html.matchAll(/role="tab" data-tab="([^"]+)"/g)].map(m => m[1]), ['dance', 'story']);
  assert.deepEqual([...html.matchAll(/data-screen="([^"]+)"/g)].map(m => m[1]), ['dance', 'story']);
  assert.ok(!/\bapp\.js\b|data-tab="(?:search|change|review|discover)"/.test(html));
  for (const file of ['common.js', 'nisar.js', 'chart.js', 'vendor/maplibre-gl.js', 'vendor/maplibre-gl.css']) {
    assert.ok(html.includes(file)); assert.ok(fs.existsSync(path.join(root, file)));
  }
});

test('demo banner markup exists, starts hidden, and is distinct from the dev sample banner', () => {
  const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
  assert.match(html, /<div id="demo-banner" class="demo-banner" role="alert" hidden>/);
  assert.match(html, /<span id="demo-banner-text">/);
  assert.match(html, /<span id="dataset-badge" class="badge" hidden>/);
  // Both live inside the stacking container so net/demo/sample banners can coexist without overlap.
  const stackOpen = html.indexOf('id="banner-stack"');
  const stackClose = html.indexOf('</div>', html.indexOf('id="demo-banner"'));
  assert.ok(stackOpen >= 0 && stackOpen < html.indexOf('id="demo-banner"') && html.indexOf('id="demo-banner"') < stackClose);
});

test('dataset provenance is loaded and the demo banner is never auto-hidden', () => {
  const src = fs.readFileSync(path.join(root, 'nisar.js'), 'utf8');
  // GET /api/nisar/dataset bootstraps the banner/badge; a failed fetch must show an explicit
  // "unknown provenance" state rather than silently assuming demo or real (plan section 4.2/7 U2).
  assert.ok(/getJSON\(`\$\{BASE\}\/dataset`\)/.test(src));
  assert.ok(src.includes('applyDatasetUnknown'));
  // The banner itself (#demo-banner) must only ever be shown/driven by dataset state, never
  // scheduled to hide itself — unlike the dev-only #sample-banner, which does use setTimeout.
  assert.ok(!src.includes("$('demo-banner').hidden = true"));
  assert.ok(!/setTimeout\([^;]*demo-banner/.test(src));
});

test('layer availability uses GET /api/nisar/{aoi}/availability, not just summary presence', () => {
  const src = fs.readFileSync(path.join(root, 'nisar.js'), 'utf8');
  assert.ok(src.includes("areaPath('availability'"));
  assert.ok(src.includes('state.availability?.layers?.[key]'));
});

test('UI source uses safe DOM operations and only the NISAR API', () => {
  for (const file of ['common.js', 'nisar.js', 'chart.js']) {
    const src = fs.readFileSync(path.join(root, file), 'utf8');
    assert.ok(!src.includes('inner' + 'HTML'), file);
    assert.ok(!/https?:\/\/(?:.*cdn|.*tiles)/.test(src), file);
  }
  const src = fs.readFileSync(path.join(root, 'nisar.js'), 'utf8');
  assert.ok(src.includes('/api/nisar'));
});

test('h builds literal text and attaches events without parsing fetched markup', async () => {
  const { h } = await modules(); let clicked = false;
  const el = h('button', { class: 'chip', onclick: () => { clicked = true; }, title: 'safe' }, '<img onerror=alert(1)>');
  assert.equal(el.className, 'chip'); assert.equal(el.attrs.title, 'safe');
  assert.equal(el.children[0].textContent, '<img onerror=alert(1)>');
  el.listeners.click(); assert.equal(clicked, true);
});

test('fetch helpers honor JSON detail, non-JSON errors, and POST JSON', async () => {
  const { getJSON, postJSON } = await modules();
  global.fetch = async () => ({ ok: false, status: 404, statusText: 'Not Found', json: async () => ({ detail: 'point outside AOI' }) });
  await assert.rejects(getJSON('/test'), /point outside AOI/);
  global.fetch = async () => ({ ok: false, status: 502, statusText: 'Bad Gateway', json: async () => { throw Error(); } });
  await assert.rejects(getJSON('/test'), /Bad Gateway/);
  global.fetch = async (_, opts) => {
    assert.equal(opts.method, 'POST'); assert.equal(opts.headers['Content-Type'], 'application/json');
    assert.equal(opts.body, '{"test":1}'); return { ok: true, json: async () => ({ ok: true }) };
  };
  assert.deepEqual(await postJSON('/test', { test: 1 }), { ok: true });
});

function descendants(node) { return [node, ...(node.children || []).flatMap(descendants)]; }

test('SVG plots real elapsed time, breaks nulls and highlights exact dates', async () => {
  const { renderChart } = await modules(); const svg = new Element('svg');
  renderChart(svg, { dates: ['2026-08-01','2026-08-02','2026-08-11','2026-08-12'], hh: [-20,-19,null,-18], hv: [-28,null,-27,-26] }, { highlightDate: '2026-08-02' });
  const nodes = descendants(svg); const hh = nodes.find(n => n.attrs?.['data-series'] === 'hh');
  assert.equal((hh.attrs.d.match(/M/g) || []).length, 2);
  const coords = [...hh.attrs.d.matchAll(/[ML]([\d.]+),([\d.]+)/g)].map(m => Number(m[1]));
  assert.ok((coords[1] - coords[0]) < (coords[2] - coords[1]) / 5);
  assert.equal(nodes.filter(n => n.attrs?.['data-highlight'] === '2026-08-02').length, 1);
  renderChart(svg, { dates: [], hh: [], hv: [] });
  assert.ok(descendants(svg).some(n => String(n.textContent).includes('No observations')));
});

// ---- Nord redesign helpers (lane UI) ----
async function helpers() { global.document = documentStub; return import('./common.js'); }

test('date formatting uses real UTC acquisition dates', async () => {
  const { fmtDate, fmtShort, validDate, daysBetween } = await helpers();
  assert.equal(fmtDate('2026-09-28'), '28 SEP 2026');
  assert.equal(fmtShort('2026-09-04'), '04 SEP');
  assert.equal(validDate('2026-13-40'), false);
  assert.equal(validDate('2026-09-28'), true);
  assert.equal(daysBetween('2026-09-16', '2026-09-28'), 12);
});

test('timeline gaps merge mission gaps with long revisit gaps, deduplicated', async () => {
  const { timelineGaps } = await helpers();
  const dates = ['2026-07-30', '2026-08-23', '2026-09-04'];
  const gaps = timelineGaps(dates, [['2026-08-01', '2026-08-20', 'Not acquiring'], ['2026-08-01', '2026-08-20', 'Not acquiring'], ['bad']]);
  assert.deepEqual(gaps, [['2026-08-01', '2026-08-20', 'Not acquiring']]); // revisit gap already explained
  // a mission gap that only partly overlaps a long revisit interval still explains it (no double hatch)
  assert.equal(timelineGaps(['2026-07-26', '2026-08-19'], [['2026-08-01', '2026-08-20', 'Not acquiring']]).length, 1);
  const unexplained = timelineGaps(dates, []);
  assert.equal(unexplained.length, 1);
  assert.deepEqual(unexplained[0].slice(0, 2), ['2026-07-30', '2026-08-23']);
});

test('peak water and story steps come only from real summary values', async () => {
  const { peakWater, storySteps } = await helpers();
  const summary = { water_km2: { '2026-06-12': 40, '2026-09-16': 70, '2026-09-28': 142, '2026-10-22': 71, 'junk': 9, '2026-11-03': null } };
  const peak = peakWater(summary);
  assert.equal(peak.date, '2026-09-28'); assert.equal(peak.value, 142);
  assert.ok(Math.abs(peak.ratio - 3.55) < 1e-9);
  assert.deepEqual(storySteps(summary), { before: '2026-09-16', peak: '2026-09-28', after: '2026-10-22' });
  assert.equal(peakWater({ water_km2: {} }), null);
  assert.equal(peakWater(null), null);
  assert.deepEqual(storySteps({ water_km2: { '2026-06-12': 5 } }), { before: null, peak: '2026-06-12', after: null });
});

test('story pair brackets the event, fire ends at peak HV drop, else largest window', async () => {
  const { storyPair, headlineChange, driverGroupsOf } = await helpers();
  const dates = ['2026-07-03', '2026-07-15', '2026-07-27', '2026-10-19'];
  const changes = [
    { date_a: '2026-07-03', date_b: '2026-07-15', inc_km2: 1, dec_km2: 1 },
    { date_a: '2026-07-15', date_b: '2026-07-27', inc_km2: 2, dec_km2: 2 },
    { date_a: '2026-07-27', date_b: '2026-10-19', inc_km2: 50, dec_km2: 9 },
  ];
  assert.deepEqual(storyPair({ dates }, '2026-07-16', 'flood'), ['2026-07-15', '2026-07-27']);
  assert.deepEqual(storyPair({ dates, burn_km2: { '2026-07-27': 5, '2026-10-19': 90 } }, '2026-07-16', 'fire'), ['2026-07-15', '2026-10-19']);
  assert.deepEqual(storyPair({ dates, changes }, null, 'ice'), ['2026-07-27', '2026-10-19']);
  assert.deepEqual(storyPair({ dates, changes }, '2020-01-01', 'ice'), ['2026-07-27', '2026-10-19']); // event before data
  assert.equal(storyPair({ dates: ['2026-07-03'] }, null, 'ice'), null);
  assert.equal(headlineChange({ changes }, '2026-07-20').date_a, '2026-07-15');
  assert.equal(headlineChange({ changes }, null).date_a, '2026-07-27');
  const g = driverGroupsOf({ harvest: 2, 'crop growth': 3, uncertain: 10, flooding: 1, mystery: 4, 'biomass loss': 0 },
    [{ key: 'water', label: 'W', drivers: ['flooding'] }, { key: 'people', label: 'P', drivers: ['crop growth', 'harvest'] }, { key: 'forest', label: 'F', drivers: ['biomass loss'] }]);
  assert.deepEqual(g.groups.map(x => [x.key, x.km2]), [['water', 1], ['people', 5], ['other', 4]]);
  assert.equal(g.uncertain, 10); assert.equal(g.total, 20);
});

test('story pair for a drying lake (first vs least water) and a melt season (winter ref vs peak wet snow)', async () => {
  const { storyPair } = await helpers();
  const dates = ['2025-11-06', '2026-03-06', '2026-07-16', '2026-10-20'];
  assert.deepEqual(storyPair({ dates, water_km2: { '2025-11-06': 120, '2026-03-06': 90, '2026-07-16': 0.5, '2026-10-20': 2 } }, null, 'drying'), ['2025-11-06', '2026-07-16']);
  assert.deepEqual(storyPair({ dates, melt_km2: { '2026-03-06': 1, '2026-07-16': 300, '2026-10-20': 20 }, provenance: { melt_ref: ['2025-11-06'] } }, null, 'melt'), ['2025-11-06', '2026-07-16']);
  assert.deepEqual(storyPair({ dates, changes: [] }, null, 'melt'), ['2025-11-06', '2026-10-20']); // no melt data: falls back
  assert.deepEqual(storyPair({ dates, water_rules: false, water_km2: { '2026-07-16': 0.5 } }, null, 'drying'), ['2025-11-06', '2026-10-20']);
});

test('regions are ordered by area with stable ids; uncertain stays uncertain', async () => {
  const { regionList, driverOf } = await helpers();
  const fc = { features: [
    { properties: { area_km2: 2, explanation: { driver: 'harvest' } } },
    { properties: { area_km2: 96.4, explanation: JSON.stringify({ driver: 'flooding' }) } },
    { properties: { area_km2: 'x', explanation: null } },
  ] };
  const regions = regionList(fc);
  assert.deepEqual(regions.map(r => r.id), ['R-01', 'R-02', 'R-03']);
  assert.equal(driverOf(regions[0].feature), 'flooding');
  assert.equal(driverOf(regions[2].feature), 'uncertain');
  assert.deepEqual(regionList(null), []);
});

test('heuristic confidence maps 0..1 to five segments and clamps', async () => {
  const { confidenceSegments } = await helpers();
  assert.equal(confidenceSegments(0.8), 4);
  assert.equal(confidenceSegments(0), 0);
  assert.equal(confidenceSegments(7), 5);
  assert.equal(confidenceSegments('0.9'), null);
});

test('scale bar picks a round distance no wider than the max', async () => {
  const { niceScale } = await helpers();
  const s = niceScale(100, 96); // 100 m/px -> 9.6 km max
  assert.equal(s.label, '5 km'); assert.equal(s.px, 50);
  assert.equal(niceScale(1, 96).label, '50 m');
});

test('story thumbnail mosaic covers the whole AOI inside the served zoom range', async () => {
  const { tilesForBbox } = await helpers();
  const bbox = [83.80, 26.85, 84.60, 27.60];
  const m = tilesForBbox(bbox);
  assert.ok(m.z >= 6 && m.z <= 16);
  assert.ok(m.tiles.length >= 1 && m.tiles.length <= 16);
  const [vx, vy, vw, vh] = m.view;
  assert.ok(vw > 0 && vh > 0 && vw <= 1024);
  // every corner of the view lies on some tile
  for (const [px, py] of [[vx, vy], [vx + vw - 1, vy + vh - 1]]) {
    assert.ok(m.tiles.some(t => px >= t.px && px < t.px + 256 && py >= t.py && py < t.py + 256));
  }
  assert.equal(m.tiles[0].x, Math.floor((83.80 + 180) / 360 * 2 ** m.z));
});

test('snapToPass snaps to the nearest real pass and never lands inside a gap', async () => {
  const { snapToPass } = await helpers();
  const dates = ['2026-07-30', '2026-08-11', '2026-08-23', '2026-09-04'];
  assert.equal(snapToPass(dates, [], 0), '2026-07-30');
  assert.equal(snapToPass(dates, [], 100), '2026-09-04');
  assert.equal(snapToPass(dates, [], 40), '2026-08-11'); // 40% of 36 days = day 14.4 -> 08-11 (day 12)
  assert.equal(snapToPass(dates, [], 55), '2026-08-23'); // day 19.8 -> 08-23 (day 24) vs 08-11 (day 12)
  // a pass reported inside an outage gap is skipped
  assert.equal(snapToPass(dates, [['2026-08-05', '2026-08-15', 'Not acquiring']], 40), '2026-08-23'); // 08-11 is inside the gap
  assert.equal(snapToPass([], [], 50), null);
  assert.equal(snapToPass(['2026-08-01'], [], 90), '2026-08-01');
});

test('next pass estimate is last pass + 12 days; swipe keys step 5 percent', async () => {
  const { nextPassEstimate, swipeDelta } = await helpers();
  assert.equal(nextPassEstimate('2026-11-03'), '2026-11-15');
  assert.equal(nextPassEstimate('2026-12-25'), '2027-01-06');
  assert.equal(nextPassEstimate('bad'), null);
  assert.equal(swipeDelta('ArrowRight'), 5); assert.equal(swipeDelta('ArrowLeft'), -5);
  assert.equal(swipeDelta('PageUp'), 10); assert.equal(swipeDelta('x'), null);
});

test('compare chips insert one disabled gap chip between passes spanning an outage', async () => {
  const { compareChips } = await helpers();
  const dates = ['2026-07-30', '2026-08-23', '2026-09-04'];
  const chips = compareChips(dates, [['2026-08-01', '2026-08-20', 'Not acquiring'], ['2026-08-01', '2026-08-20', 'Not acquiring']]);
  assert.deepEqual(chips.map(c => c.gap ? 'gap' : c.date), ['2026-07-30', 'gap', '2026-08-23', '2026-09-04']);
  assert.equal(chips[1].reason, 'Not acquiring');
  assert.equal(compareChips(dates, []).filter(c => c.gap).length, 0);
});

test('outlines start off for the default per-date HH layer and Explore in Dance turns them on after setLayer', () => {
  const src = fs.readFileSync(path.join(root, 'nisar.js'), 'utf8');
  assert.match(src, /layer: 'hh', date: null, outlines: false,/);
  assert.match(src, /setLayer\(layerAvailable\(layer\) \? layer : 'hh'\); setOutlines\(layer === 'hh'\);/);
  assert.doesNotMatch(src, /setOutlines\(true\); setLayer\('hh'\);/);
});

test('gray legend and tiles use the per-AOI display range; derived layers get an HH underlay', () => {
  const src = fs.readFileSync(path.join(root, 'nisar.js'), 'utf8');
  assert.match(src, /areaPath\('display-range', aoi\)/);
  assert.match(src, /state\.ranges\[state\.aoi\?\.name\]\?\.\[key\]/);
  assert.match(src, /DERIVED\.has\(layer\) && layerAvailable\('hh'\)/);
});

test('evidence panel loads a per-region timeline story with tagged statements', () => {
  const src = fs.readFileSync(path.join(root, 'nisar.js'), 'utf8');
  assert.match(src, /areaPath\(`regions\/\$\{idx\}\/story`, aoi\)/);
  assert.match(src, /measured: \['c-meas'/);
  assert.match(src, /hypothesis: \['c-hyp'/);
  assert.match(src, /state\.selected !== pos/);
});

test('regionAt finds the region containing a point, honours holes, prefers the smallest match', async () => {
  const { regionList, regionAt } = await helpers();
  const square = (x0, y0, s, hole) => ({ type: 'Polygon', coordinates: [[[x0, y0], [x0 + s, y0], [x0 + s, y0 + s], [x0, y0 + s], [x0, y0]], ...(hole ? [hole] : [])] });
  const fc = { features: [
    { geometry: square(0, 0, 10, [[4, 4], [6, 4], [6, 6], [4, 6], [4, 4]]), properties: { area_km2: 100 } },
    { geometry: square(1, 1, 2), properties: { area_km2: 4 } },
    { geometry: { type: 'MultiPolygon', coordinates: [square(20, 20, 1).coordinates] }, properties: { area_km2: 1 } },
  ] };
  const regions = regionList(fc);
  assert.equal(regions[regionAt(regions, 2, 2)].idx, 1);
  assert.equal(regions[regionAt(regions, 8, 8)].idx, 0);
  assert.equal(regionAt(regions, 5, 5), -1);
  assert.equal(regions[regionAt(regions, 20.5, 20.5)].idx, 2);
  assert.equal(regionAt(regions, 50, 50), -1);
});

test('surface disturbance outline colour differs from the HH-change "brighter" colour', () => {
  const src = fs.readFileSync(path.join(root, 'nisar.js'), 'utf8');
  assert.doesNotMatch(src, /'surface disturbance': '#D08770'/);
  assert.match(src, /regionAt\(state\.regions, event\.lngLat\.lng, event\.lngLat\.lat\)/);
});

test('asList / provenance / change pair / gap span normalise API drift honestly', async () => {
  const { asList, provenanceOf, changePairOf, pairSpansGap } = await helpers();
  assert.deepEqual(asList('one'), ['one']); assert.deepEqual(asList(['a', '', 3, 'b']), ['a', 'b']); assert.deepEqual(asList(null), []);
  assert.equal(provenanceOf(null), 'unknown'); assert.equal(provenanceOf({ mode: 'demo' }), 'synthetic');
  assert.equal(provenanceOf({ mode: 'real', synthetic: true }), 'synthetic'); assert.equal(provenanceOf({ mode: 'real' }), 'real');
  const av = { layers: { change: { date_a: '2026-09-04', date_b: '2026-09-16' } } };
  assert.deepEqual(changePairOf(av, null), ['2026-09-04', '2026-09-16']);
  const one = { changes: [{ date_a: '2026-08-01', date_b: '2026-08-13' }] };
  assert.deepEqual(changePairOf(null, one), ['2026-08-01', '2026-08-13']);
  assert.equal(changePairOf(null, { changes: [...one.changes, { date_a: '2026-08-13', date_b: '2026-08-25' }] }), null);
  assert.equal(changePairOf(null, null), null);
  assert.equal(pairSpansGap('2026-07-30', '2026-08-23', [['2026-08-01', '2026-08-20', 'x']]), true);
  assert.equal(pairSpansGap('2026-08-23', '2026-09-04', [['2026-08-01', '2026-08-20', 'x']]), false);
});

test('spot errors are mapped from the API detail, not assumed to be a radar swath', async () => {
  const { spotErrorMessage } = await helpers();
  const e = (status, message) => Object.assign(new Error(message), { status });
  assert.match(spotErrorMessage(e(404, 'point outside AOI')), /outside the data for this area/);
  assert.doesNotMatch(spotErrorMessage(e(404, 'point outside AOI')), /swath/);
  assert.match(spotErrorMessage(e(404, 'no coverage at point')), /outside the data/);
  assert.match(spotErrorMessage(e(404, 'unknown AOI: x')), /does not know this study area/);
  assert.match(spotErrorMessage(e(404, 'outside radar swath')), /swath/);
  assert.match(spotErrorMessage(e(500, 'boom')), /Could not load this location: boom/);
});

test('check points: bbox helpers, normalisation, evidence line', async () => {
  const { bboxBounds, bboxRing, checkpointsOf, checkpointEvidenceLine } = await helpers();
  assert.deepEqual(bboxBounds([1, 2, 3, 4]), [[1, 2], [3, 4]]);
  assert.equal(bboxBounds([3, 2, 1, 4]), null); assert.equal(bboxBounds(null), null); assert.equal(bboxBounds([1, 2, 3]), null);
  assert.equal(bboxRing([1, 2, 3, 4]).length, 5);
  assert.deepEqual(checkpointsOf({}), []); assert.deepEqual(checkpointsOf({ checkpoints: 'x' }), []);
  const item = (rank, extra = {}) => ({ id: `c${rank}`, rank, name: `N${rank}`, country: 'XX', bbox: [10, 20, 11, 21], point: [10.5, 20.5], status: 'candidate',
    evidence: { nisar_dark_km2: 18, s2_before: { date: '2026-08-01', water_km2: 8.6 }, s2_after: { date: '2026-09-01', water_km2: 18.7 } },
    check: { water_dates: ['2026-08-01', '2026-09-01'], change_pair: ['2026-08-01', '2026-08-13'], recovery_date: '2026-10-01', expect: 'dark' }, ...extra });
  const list = checkpointsOf({ checkpoints: [item(2), { id: 'bad', bbox: [1, 1, 0, 0] }, item(1, { point: null, check: { water_dates: ['x', 'y'] } })] });
  assert.deepEqual(list.map(c => c.id), ['c1', 'c2']);
  assert.deepEqual(list[0].point, [10.5, 20.5]); assert.equal(list[0].waterDates, null); assert.deepEqual(list[1].waterDates, ['2026-08-01', '2026-09-01']);
  assert.equal(checkpointEvidenceLine(list[1]), 'Radar: 18 km² darker · Sentinel-2 water 8.6 → 18.7 km²');
  assert.equal(checkpointEvidenceLine({}), '');
});

test('check point verdict: single-pixel HH delta, 3 dB threshold, missing data', async () => {
  const { checkpointVerdict, fmtDeltaDb, verdictLabel } = await helpers();
  const series = { dates: ['2026-08-01', '2026-08-13', '2026-09-01'], hh: [-8, null, -13.5] };
  let v = checkpointVerdict(series, '2026-08-01', '2026-09-01');
  assert.equal(v.status, 'drop'); assert.equal(v.delta, -5.5); assert.equal(fmtDeltaDb(v.delta), '−5.5 dB'); assert.match(verdictLabel(v), /drop found \(≥3 dB\)/);
  assert.equal(checkpointVerdict({ dates: ['a', 'b'], hh: [-8, -10.9] }, 'a', 'b').status, 'none');
  assert.equal(checkpointVerdict({ dates: ['a', 'b'], hh: [-8, -11] }, 'a', 'b').status, 'drop'); // exactly 3 dB counts
  v = checkpointVerdict(series, '2026-08-01', '2026-08-13');
  assert.equal(v.status, 'nodata'); assert.equal(v.delta, null); assert.match(verdictLabel(v), /stripe or gap/);
  assert.equal(checkpointVerdict(series, '2026-08-01', '2027-01-01').status, 'nodata');
  assert.equal(checkpointVerdict(null, 'a', 'b').status, 'nodata');
  assert.equal(fmtDeltaDb(2), '+2.0 dB'); assert.equal(fmtDeltaDb(null), 'n/a');
});

test('check point real-data check: normalised, badge and one honest line', async () => {
  const { checkpointsOf, realCheckOf, checkpointBadge, checkpointRealCheckLine } = await helpers();
  const rc = { checked_on: '2026-11-14', pin_dhh_db: 2.8, water_pct: [25.3, 28.5], result: 'not_confirmed' };
  assert.deepEqual(realCheckOf(rc), { checkedOn: '2026-11-14', pinDhhDb: 2.8, waterPct: [25.3, 28.5], result: 'not_confirmed' });
  assert.equal(realCheckOf({ ...rc, result: 'confirmed' }), null); assert.equal(realCheckOf({ ...rc, checked_on: 'x' }), null); assert.equal(realCheckOf(null), null);
  const [c] = checkpointsOf({ checkpoints: [{ id: 'a', rank: 1, bbox: [1, 2, 3, 4], status: 'not_confirmed', real_check: rc }] });
  assert.equal(checkpointRealCheckLine(c), 'Real-data check 14 NOV 2026: HH at pin +2.8 dB · water in box 25 → 29 % (estimate)');
  assert.equal(checkpointRealCheckLine({}), '');
  assert.deepEqual(checkpointBadge('supported'), { text: 'SUPPORTED', cls: 'b-ok' });
  assert.deepEqual(checkpointBadge('not_confirmed'), { text: 'NOT CONFIRMED', cls: 'b-err' });
  assert.deepEqual(checkpointBadge('candidate'), { text: 'CANDIDATE', cls: 'b-cand' });
});

test('Story check-point rows come from the AOI check points, not a hard-coded list', () => {
  const src = fs.readFileSync(path.join(root, 'nisar.js'), 'utf8');
  assert.doesNotMatch(src, /const SITES = /);
  assert.match(src, /const cps = checkpointsOf\(aoi\);/);
  assert.match(src, /onclick: \(\) => goCheckpoint\(aoi\.name, c\.id\)/);
  assert.match(src, /cpVisual\(aoi, c\)/);
});

test('check point lines: radar and Sentinel-2 wording per kind, partial/cloudy badges', async () => {
  const { checkpointRadarLine, checkpointOpticalLine, checkpointBadge } = await helpers();
  const radar = { layer: 'hv', dhh_db: -2.7, dhv_db: -3.93, changed_pct: 61.9 };
  assert.equal(checkpointRadarLine({ radar }), 'NISAR HV −3.9 dB (median) · 62% of the box changed');
  assert.equal(checkpointOpticalLine({ kind: 'burn', optical: { changed_pct: 68.2, moderate_pct: 56.2, median: 0.352, clear_pct: 99.6 } }),
    'Sentinel-2 dNBR: 68% burned, 56% moderate or worse (median 0.35)');
  assert.equal(checkpointOpticalLine({ kind: 'snow', optical: { changed_pct: 12, index_before: 96.6, index_after: 84.4, clear_pct: 60 } }),
    'Sentinel-2 snow 97% → 84% of the box · 60% cloud-free');
  assert.equal(checkpointOpticalLine({ kind: 'burn', optical: null }), '');
  assert.equal(checkpointRadarLine({}), '');
  assert.deepEqual(checkpointBadge('partial'), { text: 'PARTLY SEEN', cls: 'b-est' });
  assert.deepEqual(checkpointBadge('unclear'), { text: 'TOO CLOUDY', cls: 'b-cand' });
});

test('findings panel shows an area synthesis card fed by GET /{aoi}/synthesis with clickable clusters', () => {
  const src = fs.readFileSync(path.join(root, 'nisar.js'), 'utf8');
  assert.match(src, /nodes\.push\(synthesisCard\(\)\)/);
  assert.match(src, /areaPath\('synthesis', aoi\)/);
  assert.match(src, /onclick: \(\) => showCluster\(c\)/);
  assert.match(src, /\['in', \['get', '_idx'\], \['literal', c\.region_idx/);
});

test('decluttered panels: folds persist, outline click opens evidence only', () => {
  const src = fs.readFileSync(path.join(root, 'nisar.js'), 'utf8');
  assert.match(src, /function fold\(id, title, body, hint\)/);
  assert.match(src, /state\.folds\.has\(id\)/);
  assert.match(src, /if \(feature && pos >= 0\) \{ closeSpot\(\); showRegion\(pos\); return; \}/);
  const dash = src.slice(src.indexOf('function renderDashboard'), src.indexOf('function savedConfirm'));
  assert.ok(dash.indexOf("peakWater(s)") < dash.indexOf('synthesisCard()'), 'headline comes before the synthesis');
  assert.match(dash, /fold\('narrative', 'Full written summary'/);
});

test('selected check point label does not reuse the global .sel dropdown class', () => {
  const src = fs.readFileSync(path.join(root, 'nisar.js'), 'utf8');
  const css = fs.readFileSync(path.join(root, 'style.css'), 'utf8');
  assert.doesNotMatch(src, /classList\.toggle\('sel'/);
  assert.match(css, /\.cp-label\.cp-sel \{/);
  assert.match(src, /\$\('cp-list'\)\.querySelector\('\[aria-pressed="true"\]'\)\?\.after\(\$\('cp-card'\)\)/);
});
