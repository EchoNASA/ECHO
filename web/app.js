"use strict";
const $ = (s) => document.querySelector(s);
const state = { bbox: null, sensors: new Set(), lastQuery: "", selected: null, scenes: [] };

// DOM builder: all dynamic text goes through text nodes (never innerHTML)
function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) if (kid != null) el.append(kid instanceof Node ? kid : String(kid));
  return el;
}

async function api(path, opts = {}) {
  const res = await fetch(path, opts);
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || res.statusText);
  return res;
}
const getJSON = async (p) => (await api(p)).json();
const postJSON = async (p, body) =>
  (await api(p, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })).json();
const analyst = () => $("#analyst").value.trim() || "analyst";
const fmt = (x, d = 3) => (x == null ? "–" : Number(x).toFixed(d));

function filterQS() {
  const p = new URLSearchParams({ bbox: state.bbox.map((v) => v.toFixed(5)).join(",") });
  if ($("#start").value) p.set("start", $("#start").value);
  if ($("#end").value) p.set("end", $("#end").value);
  if (state.sensors.size) p.set("sensors", [...state.sensors].join(","));
  return p;
}

// ---------- map (the ingested scenes are the basemap; nothing is fetched from the internet) ----------
const map = new maplibregl.Map({
  container: "map",
  style: { version: 8, sources: {}, layers: [{ id: "bg", type: "background", paint: { "background-color": "#0a0a0f" } }] },
  center: [72.92, 19.09], zoom: 10, attributionControl: false,
});
// the previous scene stays underneath until the new one has loaded, so switching dates never flashes black
let sceneSeq = 0;
function showScene(id) {
  const name = `scene-${++sceneSeq}`;
  map.addSource(name, { type: "raster", tiles: [`/api/scenes/${id}/tiles/{z}/{x}/{y}.png`], tileSize: 256 });
  map.addLayer({ id: name, type: "raster", source: name, paint: { "raster-fade-duration": 150 } }, "cands-fill");
  const drop = () => {
    if (map.getSource(name) && !map.isSourceLoaded(name)) return;
    map.off("sourcedata", drop);
    for (const l of map.getStyle().layers) {
      const n = Number(l.id.split("-")[1]);
      if (l.id.startsWith("scene-") && n < Number(name.split("-")[1])) { map.removeLayer(l.id); map.removeSource(l.id); }
    }
  };
  map.on("sourcedata", drop);
}
const setGeo = (features) => map.getSource("cands")?.setData({ type: "FeatureCollection", features });
const boxGeom = (r) => ({ type: "Polygon", coordinates: [[[r.minx, r.miny], [r.maxx, r.miny], [r.maxx, r.maxy], [r.minx, r.maxy], [r.minx, r.miny]]] });
const feature = (geometry, status = "pending") => ({ type: "Feature", properties: { status }, geometry });
const focus = (r) => map.fitBounds([[r.minx, r.miny], [r.maxx, r.maxy]], { padding: 80, maxZoom: 15 });

function setAoi(b) {
  state.bbox = b;
  $("#aoi-text").textContent = `AOI ${b.map((v) => v.toFixed(3)).join(", ")}`;
}
$("#aoi-view").onclick = () => {
  const b = map.getBounds();
  setAoi([b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]);
};

map.on("load", async () => {
  map.addSource("cands", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
  map.addLayer({ id: "cands-fill", type: "fill", source: "cands", paint: {
    "fill-color": ["match", ["get", "status"], "confirmed", "#5cffc6", "rejected", "#ff5c6e", "suppressed", "#777777", "#ffdc78"],
    "fill-opacity": 0.25 } });
  map.addLayer({ id: "cands-line", type: "line", source: "cands", paint: { "line-color": "#00d4ff", "line-width": 1.5 } });
  const { scenes, aoi } = await getJSON("/api/scenes");
  state.scenes = scenes;
  setAoi(aoi);
  map.fitBounds([[aoi[0], aoi[1]], [aoi[2], aoi[3]]], { padding: 40 });
  const optical = scenes.filter((s) => s.modality === "optical");
  // every ingested scene can be the basemap; SAR renders as grayscale backscatter, never as colour
  $("#scene").replaceChildren(...scenes.map((s) => h("option", { value: s.id },
    `${s.acq_time.slice(0, 10)} · ${s.sensor}${s.modality === "sar" ? " SAR" : ""}`)));
  $("#scene").onchange = (e) => showScene(e.target.value);
  if (optical.length) { showScene(optical[optical.length - 1].id); $("#scene").value = optical[optical.length - 1].id; }
  // search filters only apply to optical tiles (SAR is not semantically embedded)
  const sensors = [...new Set(optical.map((s) => s.sensor))];
  $("#sensors").replaceChildren(...sensors.map((s) => h("label", { class: "chip" },
    h("input", { type: "checkbox", onchange: (e) => (e.target.checked ? state.sensors.add(s) : state.sensors.delete(s)) }), ` ${s}`)));
});

// ---------- tabs ----------
function showTab(name) {
  document.querySelectorAll("[role=tab]").forEach((t) => t.setAttribute("aria-selected", String(t.dataset.tab === name)));
  document.querySelectorAll("[data-screen]").forEach((s) => (s.hidden = s.dataset.screen !== name));
  if (name === "review") loadQueue();
}
document.querySelectorAll("[role=tab]").forEach((t) => (t.onclick = () => showTab(t.dataset.tab)));

// ---------- search ----------
function resultCard(r) {
  return h("article", { class: "card glass-panel" },
    h("img", { src: `/api/tiles/${r.tile_id}.png`, alt: `tile ${r.cell}`, loading: "lazy" }),
    h("div", { class: "mono meta" }, `${fmt(r.score)} · ${r.sensor} · ${r.acq_time.slice(0, 10)}`),
    h("div", { class: "actions" },
      h("button", { onclick: () => focus(r) }, "Map"),
      h("button", { class: "ok", onclick: (e) => mark(r, true, e.currentTarget.closest("article")) }, "Relevant"),
      h("button", { class: "bad", onclick: (e) => mark(r, false, e.currentTarget.closest("article")) }, "Irrelevant"),
      h("button", { onclick: () => similarTile(r) }, "Similar"),
      r.cluster != null && r.cluster >= 0 ? h("button", { onclick: () => openCluster(r.cluster) }, `Cluster ${r.cluster}`) : null));
}
function showResults(list, label) {
  $("#results").replaceChildren(...list.map(resultCard));
  $("#search-status").textContent = label;
  setGeo(list.map((r) => feature(boxGeom(r))));
}
$("#search-form").onsubmit = async (e) => {
  e.preventDefault();
  state.lastQuery = $("#q").value.trim();
  if (!state.lastQuery) return;
  $("#query-img").hidden = true;
  $("#search-status").textContent = "Searching...";
  try {
    const p = filterQS();
    p.set("q", state.lastQuery);
    const { results } = await getJSON(`/api/search?${p}`);
    showResults(results, `${results.length} results`);
  } catch (err) { $("#search-status").textContent = String(err); }
};
$("#img").onchange = async (e) => {
  const f = e.target.files[0];
  if (!f) return;
  const body = new FormData();
  body.append("file", f);
  $("#search-status").textContent = "Searching image...";
  $("#query-img").src = URL.createObjectURL(f);
  $("#query-img").hidden = false;
  try {
    const { results } = await (await api(`/api/search/image?${filterQS()}`, { method: "POST", body })).json();
    showResults(results, `${results.length} visually similar hits`);
  } catch (err) { $("#search-status").textContent = String(err); }
};
async function mark(r, relevant, card) {
  await postJSON("/api/judgements", { query: state.lastQuery, cell: r.cell, relevant, analyst: analyst() });
  card?.classList.remove("judged-ok", "judged-bad");
  card?.classList.add(relevant ? "judged-ok" : "judged-bad");
}
$("#refine").onclick = async () => {
  if (!state.lastQuery) return;
  $("#search-status").textContent = "Refining...";
  const p = filterQS();
  p.set("q", state.lastQuery);
  p.set("feedback", "true");
  const { results } = await getJSON(`/api/search?${p}`);
  showResults(results, `${results.length} results (Rocchio feedback)`);
};

// ---------- discover ----------
async function similarTile(r) {
  showTab("discover");
  const { results } = await getJSON(`/api/tiles/${r.tile_id}/similar?bbox=${state.bbox.map((v) => v.toFixed(5)).join(",")}`);
  $("#cluster-title").textContent = `Similar to ${r.cell}`;
  $("#cluster-grid").replaceChildren(...results.map(resultCard));
  setGeo(results.map((r) => feature(boxGeom(r))));
  focus(r);
}
async function openCluster(cid) {
  showTab("discover");
  const { label, members } = await getJSON(`/api/clusters/${cid}`);
  $("#cluster-title").textContent = `Cluster ${cid} · [${label.join(", ")}]`;
  $("#cluster-grid").replaceChildren(...members.map(resultCard));
  setGeo(members.map((r) => feature(boxGeom(r))));
  if (members.length) map.fitBounds([[members[0].minx, members[0].miny], [members[0].maxx, members[0].maxy]]);
}

// ---------- change detection ----------
$("#run-detect").onclick = async () => {
  $("#detect-status").textContent = "Detecting...";
  try {
    // DetectBody wants a numeric bbox and both dates; default the window to the whole archive
    const res = await postJSON("/api/detect", { bbox: state.bbox, start: $("#start").value || "2019-01-01",
      end: $("#end").value || new Date().toISOString().slice(0, 10), analyst: analyst() });
    const sc = (id) => { const s = state.scenes.find((x) => x.id === id); return s ? `${s.sensor} ${s.acq_time.slice(0, 10)}` : id; };
    $("#detect-status").textContent = res.reason ||
      `${res.candidates} candidates · ${res.suppressed} suppressed as false alarms · ${sc(res.before)} → ${sc(res.after)}`;
    if (res.candidates > 0) loadQueue(); // automatically pull new candidates into review
  } catch (err) { $("#detect-status").textContent = String(err); }
};

// ---------- evidence timeline + provenance (rendered from the candidate's stored history) ----------
const LANES = [["S2", "Sentinel-2"], ["S1", "Sentinel-1 SAR"], ["LC", "Landsat"]];
const laneOf = (sensor) => (LANES.find(([p]) => sensor.startsWith(p)) || [sensor, sensor])[1];
const evidenceOf = (c) => c.history.find((s) => s.step === "timeline")?.evidence || [];
// "S2A_MSIL2A_20230122T054131_..." -> "S2A 2023-01-22"
function productLabel(pid) {
  const d = pid.split("_").find((t) => /^\d{8}(T\d{6})?$/.test(t));
  return d ? `${pid.split("_")[0]} ${d.slice(0, 4)}-${d.slice(4, 6)}-${d.slice(6, 8)}` : pid;
}

function earliestLine(c) {
  const first = evidenceOf(c).find((e) => e.date === c.earliest_date && e.changed);
  return h("p", { class: "earliest mono" }, "Earliest supported change ",
    h("strong", {}, c.earliest_date || "–"),
    first ? h("span", { class: "dim" }, ` · ${first.sensor} · ${first.method}`) : null);
}

function timeline(c) {
  const ev = evidenceOf(c);
  if (!ev.length) return null;
  const t = (d) => Date.parse(d);
  const t0 = t(ev[0].date), t1 = t(ev[ev.length - 1].date), span = Math.max(t1 - t0, 1);
  const x = (d) => `${((t(d) - t0) / span) * 100}%`;
  const lanes = LANES.map(([, name]) => name).filter((name) => ev.some((e) => laneOf(e.sensor) === name));
  const years = [];
  for (let y = new Date(t0).getUTCFullYear() + 1; y <= new Date(t1).getUTCFullYear(); y++) years.push(y);
  return h("figure", { class: "timeline", "aria-label": "Evidence timeline" },
    ...lanes.map((name) => h("div", { class: "lane" },
      h("span", { class: "lane-name mono" }, name),
      h("div", { class: "track" },
        ...ev.filter((e) => laneOf(e.sensor) === name).map((e) => h("i", {
          class: `dot ${!e.usable ? "unusable" : e.changed ? "changed" : "same"}`, style: `left:${x(e.date)}`,
          title: `${e.date} · ${e.sensor} · ${e.method} · ${!e.usable ? "not usable" : e.changed ? "changed" : "no change"}`,
        }))))),
    h("div", { class: "lane axis" }, h("span", { class: "lane-name" }),
      h("div", { class: "track" },
        ...years.map((y) => h("span", { class: "tick mono", style: `left:${x(`${y}-01-01`)}` }, String(y))),
        c.earliest_date ? h("span", { class: "marker", style: `left:${x(c.earliest_date)}` }) : null)),
    h("figcaption", { class: "mono dim" },
      h("i", { class: "dot changed" }), " changed  ", h("i", { class: "dot same" }), " no change  ",
      h("i", { class: "dot unusable" }), " not usable (cloud, sensor cannot see this feature)"));
}

function qualityRow(c) {
  const q = c.flags.quality || {};
  const shown = Object.entries(q).filter(([, v]) => v > 0);
  return h("div", { class: "row" },
    ...(c.flags.suppressed || []).map((s) => h("span", { class: "badge warn" }, `suppressed: ${s}`)),
    ...shown.map(([k, v]) => h("span", { class: "badge" }, `${k} ${(v * 100).toFixed(0)}%`)),
    shown.length || (c.flags.suppressed || []).length ? null : h("span", { class: "badge" }, "clear: no cloud, shadow, snow or haze"));
}

function historyItem(s) {
  const f = (x, d = 2) => (x == null ? "–" : Number(x).toFixed(d));
  const line = {
    pair: () => `${productLabel(s.before)} → ${productLabel(s.after)} · same family ${s.family} · season gap ${s.season_gap_days} d` +
      (s.sar_pair ? ` · SAR ${productLabel(s.sar_pair[0])} → ${productLabel(s.sar_pair[1])}` : ""),
    coregister: () => `${s.method} · shift ${s.shift_px.map((v) => f(v, 1)).join(", ")} px`,
    normalize: () => `${s.method} · r² ${f(s.min_r2, 3)}`,
    stage_a: () => `${s.method} · threshold ${s.threshold} · magnitude ×${f(s.magnitude_ratio)}`,
    stage_b: () => `${s.model} · score ${f(s.score, 3)} · weights ${s.sha256.slice(0, 12)}…`,
    sar: () => (s.pair ? `log-ratio · mean ΔVV ${f(s.mean_delta_vv_db)} dB` : "no same-orbit SAR pair in window"),
    classify: () => `rules ${s.rules} · ΔNDVI ${f(s.indices.d_ndvi)} · ΔNDBI ${f(s.indices.d_ndbi)} · ΔMNDWI ${f(s.indices.d_mndwi)}` +
      (s.zero_shot ? ` · zero-shot → ${s.zero_shot.override}` : ""),
    timeline: () => `${s.evidence.length} dated observations across ${new Set(s.evidence.map((e) => laneOf(e.sensor))).size} sensors`,
    quality: () => `prior confidence ${f(s.prior_confidence, 3)} · ${s.suppressed.length ? s.suppressed.join("; ") : "not suppressed"}`,
  }[s.step];
  if (s.code_version) return h("li", {}, h("span", { class: "step" }, "code"), `version ${s.code_version}`);
  return h("li", {}, h("span", { class: "step" }, s.step ? s.step.replace("_", " ") : "event"),
    line ? line() : JSON.stringify(s));
}

// ---------- review ----------
let queue = [];
function bindCompare(c) {
  $("#cand-detail").replaceChildren(
    h("div", { class: "row" },
      h("strong", { class: "mono" }, c.cell),
      h("span", { class: "badge" }, c.change_type),
      h("span", { class: "badge" }, `Conf: ${fmt(c.confidence)} / Learn: ${fmt(c.learned)}`),
      h("span", { class: "badge" }, `${Math.round(c.area_m2)} m²`),
      c.status !== "pending" ? h("span", { class: `badge ${c.status === "confirmed" ? "ok" : c.status === "rejected" ? "bad" : "warn"}` }, c.status) : null,
    ),
    h("div", { class: "row" },
      h("button", { onclick: () => focus(c) }, "Map"),
      h("button", { onclick: () => getJSON(`/api/candidates/${c.id}/similar`).then(r => {
        showTab("discover");
        $("#cluster-title").textContent = `Changes similar to ${c.id}`;
        $("#cluster-grid").replaceChildren(...r.results.map((r) => h("article", { class: "card glass-panel" },
          h("img", { src: `/api/candidates/${r.id}/after.png`, alt: "after" }),
          h("div", { class: "mono meta" }, `${fmt(r.score)} · ${r.change_type}`),
          h("button", { onclick: () => { showTab("change"); loadCand(r); } }, "Review"))));
        setGeo(r.results.map((r) => feature(boxGeom(r), r.status)));
      }) }, "Similar changes")
    ),
    earliestLine(c),
    timeline(c),
    qualityRow(c),
    h("h3", { class: "sub" }, "Processing history"),
    h("ol", { class: "history mono" }, ...c.history.map(historyItem)),
    h("details", {}, h("summary", {}, "Feature engineering"), h("pre", {}, JSON.stringify(c.features, null, 2))),
    h("details", {}, h("summary", {}, "History / Suppressions"), h("pre", {}, JSON.stringify(c.flags, null, 2) + "\n" + JSON.stringify(c.history, null, 2)))
  );
  $("#cmp-before").src = `/api/candidates/${c.id}/before.png`;
  const after = () => $("#show-mag").checked ? `/api/candidates/${c.id}/magnitude.png` : `/api/candidates/${c.id}/after.png`;
  $("#cmp-after").src = after();
  $("#show-mag").onchange = () => { $("#cmp-after").src = after(); };
  $("#cmp-slider").oninput = (e) => { $("#cmp-after").style.clipPath = `inset(0 0 0 ${e.target.value}%)`; };
  $("#compare").hidden = false;
  focus(c);
  state.selected = c;
}
async function loadCand(c) {
  const full = await getJSON(`/api/candidates/${c.id}`);
  bindCompare(full);
}
function queueItem(c) {
  const score = fmt(c.score);
  return h("li", { class: "glass-panel card" },
    h("div", { class: "pair" },
      h("img", { src: `/api/candidates/${c.id}/before.png`, alt: "before" }),
      h("img", { src: `/api/candidates/${c.id}/after.png`, alt: "after" })),
    h("div", { class: "mono meta row" }, c.cell, h("span", { class: "grow" }), h("strong", {}, score)),
    h("div", { class: "mono meta" }, `${c.change_type} · ${c.event} · earliest ${c.earliest_date || "–"} · ${Math.round(c.area_m2)} m²`),
    c.flags.suppressed?.length ? h("div", { class: "row" }, ...c.flags.suppressed.map((s) => h("span", { class: "badge warn" }, s))) : null,
    h("meter", { min: 0, max: 1, value: c.score, title: `Confidence: ${fmt(c.confidence)}\nReranker: ${fmt(c.learned)}` }),
    h("div", { class: "actions" },
      h("button", { onclick: () => { showTab("change"); loadCand(c); } }, "View"),
      h("button", { class: "ok", onclick: () => submitReview(c, "confirm") }, "Confirm"),
      h("button", { class: "bad", onclick: () => submitReview(c, "reject") }, "Reject")));
}
async function loadQueue() {
  const s = $("#queue-status").value;
  const { candidates, ranking } = await getJSON(`/api/candidates?status=${s}`);
  queue = candidates;
  $("#queue").replaceChildren(...queue.map(queueItem));
  $("#rank-info").textContent = `${queue.length} item${queue.length === 1 ? "" : "s"}. Ranker w=${fmt(ranking.weight)}, reviews=${ranking.reviews}. ${ranking.model ? "Learned." : "Prior."}`;
  setGeo(queue.map((c) => feature(c.geom, c.status)));
}
$("#queue-status").onchange = loadQueue;

async function submitReview(c, action) {
  try {
    const note = state.selected?.id === c.id ? $("#q").value : ""; // could add a real note field
    const { ledger_hash } = await postJSON(`/api/candidates/${c.id}/review`, { action, analyst: analyst(), note });
    if (state.selected?.id === c.id) loadCand(c); // refresh detail view
    await loadQueue(); // refresh queue (removes from pending, adds to confirmed/rejected)
    $("#rank-info").textContent += ` ${action === "confirm" ? "Confirmed" : "Rejected"} ${c.cell} · ledger ${ledger_hash.slice(0, 12)}…`;
    checkLedger();
  } catch (err) { $("#rank-info").textContent = String(err); }
}

$("#export").onclick = async () => {
  if (!queue.length) return;
  const ids = queue.map((c) => c.id);
  const res = await api("/api/export", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ids, analyst: analyst() }) });
  const fc = await res.json();
  const sha = res.headers.get("X-Orion-SHA256");
  const blob = new Blob([JSON.stringify(fc, null, 2)], { type: "application/geo+json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `orion-export-${new Date().toISOString().slice(0, 10)}.geojson`;
  a.click();
  $("#rank-info").textContent = `Exported ${ids.length} candidate${ids.length === 1 ? "" : "s"} with provenance · SHA-256 ${sha.slice(0, 16)}…`;
  checkLedger();
};

// ---------- audit ledger ----------
async function checkLedger() {
  const { ok, first_bad_id } = await getJSON("/api/ledger/verify");
  const el = $("#ledger");
  el.className = `ledger mono ${ok ? "ok" : "bad"}`;
  el.textContent = ok ? "Audit ledger verified" : `Ledger broken at entry ${first_bad_id}`;
}
checkLedger();
