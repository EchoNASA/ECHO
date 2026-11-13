// Generated with AI assistance (pi/GPT) — reviewed by lane B / pending human review
export function renderChart(svgEl, series, opts = {}) {
  const ns = 'http://www.w3.org/2000/svg';
  const make = (tag, attrs = {}, text) => {
    const el = document.createElementNS(ns, tag);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
    if (text != null) el.textContent = text;
    return el;
  };
  svgEl.replaceChildren();
  svgEl.setAttribute('viewBox', '0 0 600 250');
  svgEl.setAttribute('role', 'img');
  svgEl.setAttribute('aria-label', 'Radar backscatter at the selected location: HH and HV in decibels against acquisition date');
  const dates = Array.isArray(series?.dates) ? series.dates : [];
  const times = dates.map(date => Date.parse(date + 'T00:00:00Z'));
  if (!times.length || times.some(t => !Number.isFinite(t))) {
    svgEl.append(make('text', { x: 55, y: 110, fill: '#e8eaed' }, 'No observations at this location'));
    return;
  }
  const left = 52, right = 578, top = 28, bottom = 200;
  const min = Math.min(...times), max = Math.max(...times);
  const x = t => max === min ? (left + right) / 2 : left + (t - min) / (max - min) * (right - left);
  const y = v => top + (5 - Math.max(-35, Math.min(5, v))) / 40 * (bottom - top);
  svgEl.append(make('title', {}, 'HH (cyan) and HV (gold); gaps are missing observations. Values outside −35 to 5 dB are clipped visually.'));
  for (const value of [-35, -25, -15, -5, 5]) {
    svgEl.append(make('line', { x1: left, x2: right, y1: y(value), y2: y(value), stroke: '#ffffff20' }));
    svgEl.append(make('text', { x: left - 9, y: y(value) + 4, 'text-anchor': 'end', fill: '#b8bdc8', 'font-size': 11 }, value));
  }
  svgEl.append(make('text', { x: 12, y: 16, fill: '#b8bdc8', 'font-size': 11 }, 'dB'));
  const indices = [...new Set([0, Math.floor((dates.length - 1) / 2), dates.length - 1])];
  for (const i of indices) {
    svgEl.append(make('text', { x: x(times[i]), y: bottom + 22, 'text-anchor': i === 0 ? 'start' : i === dates.length - 1 ? 'end' : 'middle', fill: '#b8bdc8', 'font-size': 11 }, dates[i]));
  }
  for (const [key, color] of [['hh', '#00d4ff'], ['hv', '#ffdc78']]) {
    let d = '', pen = false;
    dates.forEach((date, i) => {
      const value = series[key]?.[i];
      if (typeof value !== 'number' || !Number.isFinite(value)) { pen = false; return; }
      d += `${pen ? 'L' : 'M'}${x(times[i]).toFixed(2)},${y(value).toFixed(2)} `;
      pen = true;
      const dot = make('circle', { cx: x(times[i]), cy: y(value), r: 3, fill: color });
      dot.append(make('title', {}, `${date} · ${key.toUpperCase()}: ${value.toFixed(2)} dB`));
      svgEl.append(dot);
    });
    svgEl.append(make('path', { d: d.trim(), fill: 'none', stroke: color, 'stroke-width': 2, 'data-series': key }));
  }
  const hi = dates.indexOf(opts.highlightDate);
  if (hi >= 0) svgEl.append(make('line', { x1: x(times[hi]), x2: x(times[hi]), y1: top, y2: bottom, stroke: '#e8eaed', 'stroke-dasharray': '4 4', 'data-highlight': opts.highlightDate }));
  svgEl.append(make('text', { x: left, y: 244, fill: '#00d4ff', 'font-size': 12 }, '● HH'));
  svgEl.append(make('text', { x: left + 70, y: 244, fill: '#ffdc78', 'font-size': 12 }, '● HV'));
  if (opts.comparisonNote) {
    svgEl.append(make('text', { x: left + 140, y: 244, fill: '#b8bdc8', 'font-size': 10, 'data-note': 'cohort' }, opts.comparisonNote));
  }
}
