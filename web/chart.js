// Generated with AI assistance (Claude Code) — reviewed by lane UI / pending human review
const MONTHS = ['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'];
const SERIES = { hh: { color: '#88C0D0', dash: null, label: 'HH' }, hv: { color: '#A3BE8C', dash: '5 3', label: 'HV' } };

/**
 * Spot time series: HH and HV backscatter (dB) against real elapsed time.
 * opts.highlightDate draws the playhead and a value readout; opts.gaps ([start,end,reason]) draws hatched no-data bands.
 */
export function renderChart(svgEl, series, opts = {}) {
  const ns = 'http://www.w3.org/2000/svg';
  const make = (tag, attrs = {}, text) => {
    const el = document.createElementNS(ns, tag);
    for (const [k, v] of Object.entries(attrs)) if (v != null) el.setAttribute(k, String(v));
    if (text != null) el.textContent = text;
    return el;
  };
  const W = 600, H = 176;
  svgEl.replaceChildren();
  svgEl.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svgEl.setAttribute('role', 'img');
  svgEl.setAttribute('aria-label', 'Radar backscatter at the selected location: HH and HV in decibels against acquisition date');
  const dates = Array.isArray(series?.dates) ? series.dates : [];
  const times = dates.map(date => Date.parse(date + 'T00:00:00Z'));
  if (!times.length || times.some(t => !Number.isFinite(t))) {
    svgEl.append(make('text', { x: 40, y: 90, fill: '#D8DEE9', 'font-size': 12 }, 'No observations at this location'));
    return;
  }
  const left = 40, right = 590, top = 10, bottom = 150, lo = -35, hi = 5;
  const min = Math.min(...times), max = Math.max(...times);
  const x = t => max === min ? (left + right) / 2 : left + (t - min) / (max - min) * (right - left);
  const y = v => top + (hi - Math.max(lo, Math.min(hi, v))) / (hi - lo) * (bottom - top);
  const font = { 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9.5 };
  svgEl.append(make('title', {}, 'HH (solid, circles) and HV (dashed, diamonds); gaps are missing observations. Values outside −35 to 5 dB are clipped visually.'));

  const defs = make('defs');
  const pat = make('pattern', { id: 'chart-hatch', width: 7, height: 7, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' });
  pat.append(make('rect', { width: 2, height: 7, fill: '#4C566A', 'fill-opacity': .6 }));
  defs.append(pat); svgEl.append(defs);

  for (const value of [0, -10, -20, -30]) {
    svgEl.append(make('line', { x1: left, x2: right, y1: y(value), y2: y(value), stroke: '#4C566A', 'stroke-dasharray': '2 3' }));
    svgEl.append(make('text', { x: 0, y: y(value) + 3, fill: '#D8DEE9', ...font }, value === 0 ? '0 dB' : `−${-value}`));
  }
  for (const [a, b, reason] of Array.isArray(opts.gaps) ? opts.gaps : []) {
    const ta = Date.parse(a + 'T00:00:00Z'), tb = Date.parse(b + 'T00:00:00Z');
    if (!Number.isFinite(ta) || !Number.isFinite(tb) || tb < min || ta > max) continue;
    const xa = x(Math.max(ta, min)), xb = x(Math.min(tb, max));
    if (xb - xa < 2) continue;
    const band = make('rect', { x: xa, y: top, width: xb - xa, height: bottom - top, fill: 'url(#chart-hatch)', 'data-gap': `${a}/${b}` });
    band.append(make('title', {}, `No data ${a} → ${b}: ${reason || 'no usable observation'}`));
    svgEl.append(band);
    if (xb - xa > 46) svgEl.append(make('text', { x: (xa + xb) / 2, y: top + 20, fill: '#D8DEE9', 'text-anchor': 'middle', ...font, 'font-size': 9 }, 'NO DATA'));
  }
  // month labels at real month starts
  const start = new Date(min), end = new Date(max);
  for (let d = new Date(Date.UTC(start.getUTCFullYear(), start.getUTCMonth(), 1)); d <= end; d.setUTCMonth(d.getUTCMonth() + 1)) {
    const t = Math.max(d.getTime(), min);
    svgEl.append(make('text', { x: Math.min(x(t), right - 20), y: H - 8, fill: '#D8DEE9', ...font }, MONTHS[d.getUTCMonth()]));
  }

  for (const [key, cfg] of Object.entries(SERIES)) {
    let d = '', pen = false;
    const marks = [];
    dates.forEach((date, i) => {
      const value = series[key]?.[i];
      if (typeof value !== 'number' || !Number.isFinite(value)) { pen = false; return; }
      const px = x(times[i]), py = y(value);
      d += `${pen ? 'L' : 'M'}${px.toFixed(2)},${py.toFixed(2)} `;
      pen = true;
      const mark = key === 'hh'
        ? make('circle', { cx: px, cy: py, r: 3, fill: cfg.color })
        : make('rect', { x: px - 3.5, y: py - 3.5, width: 7, height: 7, fill: cfg.color, transform: `rotate(45 ${px} ${py})` });
      mark.append(make('title', {}, `${date} · ${cfg.label}: ${value.toFixed(2)} dB`));
      marks.push(mark);
    });
    svgEl.append(make('path', { d: d.trim(), fill: 'none', stroke: cfg.color, 'stroke-width': 2, 'stroke-dasharray': cfg.dash, 'data-series': key }));
    svgEl.append(...marks);
  }

  const hiIdx = dates.indexOf(opts.highlightDate);
  if (hiIdx >= 0) {
    const hx = x(times[hiIdx]);
    svgEl.append(make('line', { x1: hx, x2: hx, y1: top, y2: bottom, stroke: '#88C0D0', 'stroke-width': 1.5, 'data-highlight': opts.highlightDate }));
    const hh = series.hh?.[hiIdx], hv = series.hv?.[hiIdx];
    if (Number.isFinite(hh)) svgEl.append(make('circle', { cx: hx, cy: y(hh), r: 5, fill: '#2E3440', stroke: '#88C0D0', 'stroke-width': 2.5 }));
    const bx = hx + 138 > right ? hx - 138 : hx + 10;
    const box = make('g', { transform: `translate(${bx},${top + 10})` });
    const [yy, mm, dd] = opts.highlightDate.split('-');
    const val = v => Number.isFinite(v) ? `${v < 0 ? '−' : ''}${Math.abs(v).toFixed(1)} dB` : 'no data';
    box.append(make('rect', { width: 128, height: 46, rx: 6, fill: '#2E3440', stroke: '#4C566A' }),
      make('text', { x: 10, y: 16, fill: '#ECEFF4', 'font-weight': 600, ...font, 'font-size': 10 }, `${dd} ${MONTHS[Number(mm) - 1]} ${yy}`),
      make('text', { x: 10, y: 29, fill: '#88C0D0', ...font, 'font-size': 10 }, `● HH  ${val(hh)}`),
      make('text', { x: 10, y: 41, fill: '#A3BE8C', ...font, 'font-size': 10 }, `◆ HV  ${val(hv)}`));
    svgEl.append(box);
  }
}

/** Small water-area-per-pass chart (km²), broken across gaps, with the selected pass marked. */
export function renderWaterChart(svgEl, entries, opts = {}) {
  const ns = 'http://www.w3.org/2000/svg';
  const make = (tag, attrs = {}, text) => {
    const el = document.createElementNS(ns, tag);
    for (const [k, v] of Object.entries(attrs)) if (v != null) el.setAttribute(k, String(v));
    if (text != null) el.textContent = text;
    return el;
  };
  const W = 328, H = 104, left = 24, right = 326, top = 12, bottom = 92;
  svgEl.replaceChildren();
  svgEl.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svgEl.setAttribute('role', 'img');
  if (!entries.length) return;
  const t = entries.map(([d]) => Date.parse(d + 'T00:00:00Z'));
  const tMin = opts.tMin ?? Math.min(...t), tMax = opts.tMax ?? Math.max(...t);
  const vMax = Math.max(...entries.map(([, v]) => v)) || 1;
  const pow = 10 ** Math.floor(Math.log10(vMax));
  const top_v = [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].map(k => k * pow).find(v => v >= vMax);
  const x = tt => tMax === tMin ? (left + right) / 2 : left + (tt - tMin) / (tMax - tMin) * (right - left);
  const y = v => bottom - v / top_v * (bottom - top);
  const font = { 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9, fill: '#D8DEE9' };
  svgEl.append(make('text', { x: 0, y: top + 3, ...font }, top_v), make('text', { x: 0, y: (top + bottom) / 2 + 3, ...font }, top_v / 2), make('text', { x: 0, y: bottom + 3, ...font }, 0));
  svgEl.append(make('path', { d: `M${left},${top} H${right} M${left},${(top + bottom) / 2} H${right} M${left},${bottom} H${right}`, stroke: '#4C566A', 'stroke-dasharray': '2 3' }));
  const gaps = Array.isArray(opts.gaps) ? opts.gaps : [];
  for (const [a, b] of gaps) {
    const ta = Date.parse(a + 'T00:00:00Z'), tb = Date.parse(b + 'T00:00:00Z');
    if (!(tb >= tMin && ta <= tMax)) continue;
    const xa = x(Math.max(ta, tMin)), xb = x(Math.min(tb, tMax));
    svgEl.append(make('rect', { x: xa, y: top - 4, width: Math.max(0, xb - xa), height: bottom - top + 4, fill: '#4C566A', 'fill-opacity': .35 }));
    if (xb - xa > 36) svgEl.append(make('text', { x: (xa + xb) / 2, y: top + 10, 'text-anchor': 'middle', ...font, 'font-size': 8.5 }, 'NO DATA'));
  }
  // split the series where a gap falls between consecutive passes
  const runs = [[]];
  entries.forEach(([d, v], i) => {
    if (i > 0) {
      const a = t[i - 1], b = t[i];
      if (gaps.some(([ga, gb]) => Date.parse(ga + 'T00:00:00Z') < b && Date.parse(gb + 'T00:00:00Z') > a)) runs.push([]);
    }
    runs.at(-1).push([x(t[i]), y(v)]);
  });
  for (const run of runs.filter(r => r.length)) {
    if (run.length === 1) {
      // A run isolated between gaps (e.g. the single pass right before a mission outage) has no line to
      // draw - "M x,y" alone with no L command is a zero-length path and renders nothing at all, making a
      // real data point silently disappear next to the "NO DATA" band instead of showing it occurred.
      const [px, py] = run[0];
      svgEl.append(make('circle', { cx: px, cy: py, r: 2.6, fill: '#88C0D0' }));
      continue;
    }
    const line = 'M' + run.map(([px, py]) => `${px.toFixed(1)},${py.toFixed(1)}`).join(' L');
    svgEl.append(make('path', { d: `${line} L${run.at(-1)[0].toFixed(1)},${bottom} L${run[0][0].toFixed(1)},${bottom} Z`, fill: '#5E81AC', 'fill-opacity': .22 }));
    svgEl.append(make('path', { d: line, fill: 'none', stroke: '#88C0D0', 'stroke-width': 1.8, 'stroke-linejoin': 'round' }));
  }
  const cur = entries.findIndex(([d]) => d === opts.currentDate);
  if (cur >= 0) {
    const cx = x(t[cur]), cy = y(entries[cur][1]);
    svgEl.append(make('line', { x1: cx, x2: cx, y1: 6, y2: bottom, stroke: '#ECEFF4' }), make('circle', { cx, cy, r: 4, fill: '#2E3440', stroke: '#ECEFF4', 'stroke-width': 2 }));
  }
}
