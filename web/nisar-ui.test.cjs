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
  assert.ok(html.includes('id="demo-banner"') && html.includes('role="alert"'));
  for (const file of ['common.js', 'nisar.js', 'chart.js', 'vendor/maplibre-gl.js', 'vendor/maplibre-gl.css']) {
    assert.ok(html.includes(file)); assert.ok(fs.existsSync(path.join(root, file)));
  }
});

test('UI source uses safe DOM operations and only the NISAR API', () => {
  for (const file of ['common.js', 'nisar.js', 'chart.js']) {
    const src = fs.readFileSync(path.join(root, file), 'utf8');
    assert.ok(!src.includes('inner' + 'HTML'), file);
    assert.ok(!/https?:\/\/(?:.*cdn|.*tiles)/.test(src), file);
  }
  const src = fs.readFileSync(path.join(root, 'nisar.js'), 'utf8');
  assert.ok(src.includes('/api/nisar'));
  assert.ok(src.includes('/dataset'), 'nisar.js must fetch /dataset');
  assert.ok(src.includes('availability'), 'nisar.js must handle /availability');
  assert.ok(!src.includes('if (!state.summary || !date || !layer) return;'), 'raster must not be gated by summary');
});

test('h builds literal text and attaches events without parsing fetched markup', async () => {
  const { h } = await modules(); let clicked = false;
  const el = h('button', { class: 'chip', onclick: () => { clicked = true; }, title: 'safe', disabled: true }, '<img onerror=alert(1)>');
  assert.equal(el.className, 'chip'); assert.equal(el.attrs.title, 'safe');
  assert.equal(el.disabled, true);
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
  renderChart(svg, { dates: ['2026-08-01','2026-08-02','2026-08-11','2026-08-12'], hh: [-20,-19,null,-18], hv: [-28,null,-27,-26] }, { highlightDate: '2026-08-02', comparisonNote: 'Multiple cohorts (2)' });
  const nodes = descendants(svg); const hh = nodes.find(n => n.attrs?.['data-series'] === 'hh');
  assert.equal((hh.attrs.d.match(/M/g) || []).length, 2);
  const coords = [...hh.attrs.d.matchAll(/[ML]([\d.]+),([\d.]+)/g)].map(m => Number(m[1]));
  assert.ok((coords[1] - coords[0]) < (coords[2] - coords[1]) / 5);
  assert.equal(nodes.filter(n => n.attrs?.['data-highlight'] === '2026-08-02').length, 1);
  assert.ok(nodes.some(n => n.attrs?.['data-note'] === 'cohort'));
  renderChart(svg, { dates: [], hh: [], hv: [] });
  assert.ok(descendants(svg).some(n => String(n.textContent).includes('No observations')));
});
