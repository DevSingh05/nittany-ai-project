"use strict";
// LCRI-Ready UI. Plain JS, no build. Every number, date, status and rule text comes from the API.
// Every label and help string comes from content.json. Server text is inserted with textContent only.
(function () {
  const API = "/api/lcri";
  const $ = (id) => document.getElementById(id);
  const SVGNS = "http://www.w3.org/2000/svg";
  let C = {};
  const state = {
    source: null, datasets: [], datasetsOk: false, system: null,
    inventory: null, scores: [], report: null, meta: null, stub: false,
    loaded: false, step: 0, showAll: false, busy: false,
    tab: "lookup", lookup: null, lookupMatches: [],
  };

  // ---- content ---------------------------------------------------------------------
  function get(path) { return path.split(".").reduce((o, k) => (o == null ? o : o[k]), C); }
  function t(path, vars) {
    let s = get(path);
    if (s == null) return "";
    if (typeof s !== "string") return s;
    if (vars) s = s.replace(/\{(\w+)\}/g, (m, k) => (vars[k] == null ? "" : String(vars[k])));
    return s;
  }
  function applyContent() {
    document.querySelectorAll("[data-c]").forEach((n) => { n.textContent = t(n.dataset.c); });
    document.querySelectorAll("[data-cph]").forEach((n) => { n.placeholder = t(n.dataset.cph); });
  }

  // ---- small DOM helpers -------------------------------------------------------------
  function el(tag, text, cls) {
    const e = document.createElement(tag);
    if (text !== undefined && text !== null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  }
  function sv(tag, attrs, parent) {
    const e = document.createElementNS(SVGNS, tag);
    Object.keys(attrs || {}).forEach((k) => e.setAttribute(k, attrs[k]));
    if (parent) parent.appendChild(e);
    return e;
  }
  function td(content, label, cls) {
    const c = el("td");
    if (content instanceof Node) c.appendChild(content); else c.textContent = content == null ? "" : String(content);
    if (label) c.dataset.label = label;
    if (cls) c.className = cls;
    return c;
  }
  function headRow(rowId, cols) {
    const tr = $(rowId); tr.replaceChildren();
    cols.forEach((h) => { const th = el("th", h); th.scope = "col"; tr.appendChild(th); });
  }
  const pct = (x) => Math.round(x * 100) + "%";
  const nf = (n) => Number(n).toLocaleString();
  function fmtDate(iso) {
    if (!iso) return t("comply.no_date");
    const d = new Date(iso + "T00:00:00");
    return isNaN(d) ? iso : d.toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" });
  }
  function fmtTime(iso) {
    if (!iso) return t("source.fetched_unknown");
    const d = new Date(iso);
    return isNaN(d) ? String(iso) : d.toLocaleString(undefined, { year: "numeric", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
  }
  function setStatus(msg, isError) {
    const s = $("status"); s.textContent = msg || ""; s.classList.toggle("error", !!isError);
  }

  // ---- icons: drawn as SVG shapes, never unicode symbols -------------------------------
  // Each shape is drawn in a 16 x 16 box centred at (8, 8) and uses currentColor.
  function shape(kind, parent, cx, cy, size) {
    const s = size || 6;
    const g = sv("g", { transform: "translate(" + cx + " " + cy + ")" }, parent);
    const stroke = { fill: "none", stroke: "currentColor", "stroke-width": "1.5", "stroke-linejoin": "round", "stroke-linecap": "round" };
    const fill = { fill: "currentColor", stroke: "currentColor", "stroke-width": "1", "stroke-linejoin": "round" };
    switch (kind) {
      case "tri": sv("path", Object.assign({ d: "M0 " + -s + " L" + s + " " + s * 0.8 + " L" + -s + " " + s * 0.8 + " Z" }, fill), g); break;
      case "diamond": sv("path", Object.assign({ d: "M0 " + -s + " L" + s + " 0 L0 " + s + " L" + -s + " 0 Z" }, stroke), g); break;
      case "dot": sv("circle", Object.assign({ r: s * 0.6 }, stroke), g); break;
      case "disc": sv("circle", Object.assign({ r: s * 0.7 }, fill), g); break;
      case "square": sv("rect", Object.assign({ x: -s * 0.8, y: -s * 0.8, width: s * 1.6, height: s * 1.6 }, fill), g); break;
      case "square-hatch": sv("rect", Object.assign({ x: -s * 0.8, y: -s * 0.8, width: s * 1.6, height: s * 1.6 }, stroke), g);
        sv("path", Object.assign({ d: "M" + -s * 0.8 + " " + s * 0.8 + " L" + s * 0.8 + " " + -s * 0.8 }, stroke), g); break;
      case "dash": sv("path", Object.assign({ d: "M" + -s * 0.8 + " 0 L" + s * 0.8 + " 0" }, stroke), g); break;
      case "unknown": sv("circle", Object.assign({ r: s * 0.8, "stroke-dasharray": "2 2.2" }, stroke), g); break;
      case "check": sv("path", Object.assign({ d: "M" + -s + " 0 L" + -s * 0.25 + " " + s * 0.75 + " L" + s + " " + -s * 0.7 }, stroke), g); break;
      case "cross": sv("path", Object.assign({ d: "M" + -s * 0.8 + " " + -s * 0.8 + " L" + s * 0.8 + " " + s * 0.8 + " M" + s * 0.8 + " " + -s * 0.8 + " L" + -s * 0.8 + " " + s * 0.8 }, stroke), g); break;
      case "ask": sv("circle", Object.assign({ r: s * 0.95, "stroke-dasharray": "2 2.2" }, stroke), g);
        sv("path", Object.assign({ d: "M" + -s * 0.35 + " " + -s * 0.3 + " Q" + -s * 0.35 + " " + -s * 0.65 + " 0 " + -s * 0.65 + " Q" + s * 0.4 + " " + -s * 0.65 + " " + s * 0.4 + " " + -s * 0.25 + " Q" + s * 0.4 + " 0 0 " + s * 0.2 + " L0 " + s * 0.35 }, stroke), g);
        sv("path", Object.assign({ d: "M0 " + s * 0.62 + " L0 " + s * 0.66 }, stroke), g); break;
      case "ring": sv("circle", Object.assign({ r: s }, stroke), g); break;
      default: sv("circle", Object.assign({ r: s * 0.6 }, stroke), g);
    }
    return g;
  }
  function icon(kind, extraClass) {
    const svg = sv("svg", { viewBox: "0 0 16 16", "aria-hidden": "true", focusable: "false" });
    if (extraClass) svg.setAttribute("class", extraClass);
    shape(kind, svg, 8, 8, 6);
    return svg;
  }
  const TIER_SHAPE = { tier_1_inspect_first: "tri", tier_2_inspect_soon: "diamond", tier_3_standard_monitoring: "dot" };
  const STATUS_SHAPE = { met: "check", due: "disc", overdue: "cross", not_applicable: "dash", needs_info: "ask", unverified_rule: "ask" };
  const MAT_SHAPE = { lead: "square", grr: "square-hatch", non_lead: "dash", unknown: "unknown" };

  function pill(shapeKind, text, cls) {
    const p = el("span", null, "pill" + (cls ? " " + cls : ""));
    p.appendChild(icon(shapeKind)); p.appendChild(document.createTextNode(text));
    return p;
  }

  // ---- art: inline same-origin SVG files if they exist, otherwise keep CSS placeholder --
  async function loadArt() {
    const nodes = Array.from(document.querySelectorAll("[data-art]"));
    const cache = {};
    await Promise.all(nodes.map(async (n) => {
      const name = n.dataset.art;
      if (!(name in cache)) {
        cache[name] = fetch("art/" + name + ".svg").then((r) => (r.ok ? r.text() : null)).catch(() => null);
      }
      const text = await cache[name];
      if (!text || text.indexOf("<svg") === -1) return;
      const doc = new DOMParser().parseFromString(text, "image/svg+xml");
      const root = doc.documentElement;
      if (!root || root.nodeName.toLowerCase() !== "svg" || doc.querySelector("parsererror")) return;
      root.setAttribute("aria-hidden", "true"); root.setAttribute("focusable", "false");
      n.replaceChildren(document.importNode(root, true));
    }));
  }

  // ---- api -------------------------------------------------------------------------
  async function api(path, opts) {
    let res;
    try { res = await fetch(API + path, opts); }
    catch (e) { const err = new Error(t("app.unreachable")); err.network = true; throw err; }
    if (!res.ok) {
      let msg = t("app.server_error", { status: res.status });
      try { const j = await res.json(); if (j.detail) msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail); } catch (e) { /* keep default */ }
      const err = new Error(msg); err.status = res.status; throw err;
    }
    return res;
  }
  const postJson = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  function download(name, text) {
    const url = URL.createObjectURL(new Blob([text], { type: "text/csv" }));
    const a = document.createElement("a");
    a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  const listOf = (j, ...keys) => (Array.isArray(j) ? j : (keys.map((k) => j && j[k]).find(Array.isArray) || []));

  // ---- stepper ---------------------------------------------------------------------
  function buildSteps() {
    const ol = $("steps"); ol.replaceChildren();
    C.steps.list.forEach((s, i) => {
      const li = el("li"); li.dataset.i = i;
      const b = el("button"); b.type = "button";
      b.append(el("span", String(i + 1), "num"), el("span", s.title, "ttl"));
      b.addEventListener("click", () => goStep(i));
      li.appendChild(b); ol.appendChild(li);
    });
  }
  function renderSteps() {
    document.querySelectorAll("#steps li").forEach((li) => {
      const i = Number(li.dataset.i), b = li.firstChild;
      const st = i === state.step ? "current" : (i < state.step ? "done" : "todo");
      li.dataset.state = st;
      if (st === "current") b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current");
      b.disabled = i > 0 && !state.loaded;
      const num = b.querySelector(".num");
      num.replaceChildren(document.createTextNode(String(i + 1)));
      if (st === "done") { const k = icon("check", "tick"); num.prepend(k); }
    });
  }
  function actionsFor(i) {
    const box = $("actions-" + i); box.replaceChildren();
    const L = C.steps.list;
    if (i > 0) { const b = el("button", t("steps.back")); b.type = "button"; b.addEventListener("click", () => goStep(i - 1)); box.appendChild(b); }
    if (i < L.length - 1 && state.loaded) {
      const b = el("button", t("steps.next", { title: L[i + 1].title }), "primary"); b.type = "button";
      b.addEventListener("click", () => goStep(i + 1)); box.appendChild(b);
    }
    if (i === L.length - 1) { const b = el("button", t("steps.restart")); b.type = "button"; b.addEventListener("click", () => goStep(0)); box.appendChild(b); }
  }
  function goStep(i, noFocus) {
    state.step = i;
    document.querySelectorAll(".panel").forEach((p) => { p.hidden = Number(p.dataset.step) !== i; });
    renderSteps();
    for (let k = 0; k < C.steps.list.length; k++) actionsFor(k);
    $("progress").textContent = t("steps.progress", { n: i + 1, total: C.steps.list.length, title: C.steps.list[i].title });
    if (state.loaded) renderMaps();
    if (!noFocus) {
      const h = document.querySelector('.panel[data-step="' + i + '"] h2');
      if (h) { h.focus({ preventScroll: true }); h.scrollIntoView({ block: "start" }); }
    }
  }

  // ---- banner and provenance ---------------------------------------------------------
  function provKind() { return state.inventory ? state.inventory.system.provenance : null; }
  // The banner follows the tab you are looking at, so it always matches the data on screen.
  function cur() {
    return state.tab === "lookup" ? state.lookup : (state.inventory ? { inventory: state.inventory, meta: state.meta, stub: state.stub } : null);
  }
  function updateBanner() {
    const b = $("banner"), c = cur(), kind = c && c.inventory ? c.inventory.system.provenance : null;
    if (!kind) { b.hidden = true; return; }
    b.hidden = false;
    let tag = t("provenance." + kind), text = "", caveat = "";
    if (kind === "synthetic") { text = t("banner.synthetic"); b.dataset.kind = "synthetic"; }
    else if (kind === "public_record") {
      text = t("banner.real", { source: c.meta.sourceName || t("provenance.public_note"), time: fmtTime(c.meta.fetchedAt) });
      caveat = t("banner.real_caveat"); b.dataset.kind = "real";
    } else { text = t("banner.supplied"); caveat = t("banner.real_caveat"); b.dataset.kind = "supplied"; }
    if (c.stub) caveat = (caveat ? caveat + " " : "") + t("banner.placeholder");
    $("banner-tag").textContent = tag; $("banner-text").textContent = text; $("banner-caveat").textContent = caveat;
  }
  function renderProvLines() {
    const kind = provKind();
    ["prov-2", "prov-3", "prov-4"].forEach((id) => {
      const p = $(id); p.replaceChildren();
      if (!kind) return;
      p.appendChild(el("span", t("provenance." + kind), "prov-tag")).dataset.kind = kind;
      p.appendChild(document.createTextNode(t("provenance." + (kind === "synthetic" ? "synthetic_note" : kind === "public_record" ? "public_note" : "supplied_note"))));
      if (kind === "public_record" && state.meta) {
        if (state.meta.sourceName) p.appendChild(document.createTextNode(" " + state.meta.sourceName + "."));
        if (state.meta.sourceUrl) { const a = el("a", t("source.source_link")); a.href = state.meta.sourceUrl; a.target = "_blank"; a.rel = "noopener"; p.appendChild(a); }
        p.appendChild(document.createTextNode(" " + t("source.fetched", { time: fmtTime(state.meta.fetchedAt) })));
      }
    });
  }

  // ---- step 1: data choice -------------------------------------------------------------
  async function loadDatasets() {
    const note = $("datasets-note");
    note.textContent = t("source.datasets_loading");
    $("src-real").disabled = true;
    try {
      const j = await (await api("/datasets")).json();
      state.datasets = listOf(j, "datasets", "items");
      state.datasetsOk = state.datasets.length > 0;
      note.textContent = state.datasetsOk ? "" : t("source.datasets_none");
    } catch (e) {
      state.datasets = []; state.datasetsOk = false; note.textContent = t("source.datasets_unreachable");
    }
    const sel = $("dataset-select"); sel.replaceChildren();
    state.datasets.forEach((d) => { const o = el("option", d.title || d.id); o.value = d.id; sel.appendChild(o); });
    $("src-real").disabled = !state.datasetsOk;
    setSource(state.datasetsOk ? "real" : "synthetic");
  }
  function datasetById(id) { return state.datasets.find((d) => String(d.id) === String(id)); }
  function setSource(v) {
    state.source = v;
    $("src-real").checked = v === "real"; $("src-synth").checked = v === "synthetic";
    $("dataset-box").hidden = !(v === "real" && state.datasetsOk);
    showDatasetMeta();
  }
  function showDatasetMeta() {
    const d = datasetById($("dataset-select").value), m = $("dataset-meta"); m.replaceChildren();
    if (!d || state.source !== "real") return;
    const rows = d.row_count != null ? t("source.dataset_meta", { rows: nf(d.row_count), license: d.license || "-" }) : t("source.dataset_meta_norows", { license: d.license || "-" });
    m.appendChild(document.createTextNode(rows + " "));
    if (d.source_url) { const a = el("a", t("source.source_link")); a.href = d.source_url; a.target = "_blank"; a.rel = "noopener"; m.appendChild(a); }
    m.appendChild(document.createTextNode(" " + t("source.fetched", { time: fmtTime(d.fetched_at) })));
  }

  async function searchSystems(ev) {
    ev.preventDefault();
    const q = $("systems-q").value.trim(), note = $("systems-note");
    $("systems-result").hidden = true;
    try {
      const j = await (await api("/systems?" + new URLSearchParams({ q: q, state: "PA" }))).json();
      const list = listOf(j, "systems", "items", "results");
      if (!list.length) { note.textContent = t("source.systems_none"); return; }
      note.textContent = t("source.systems_count", { n: list.length });
      headRow("systems-head", t("source.systems_cols"));
      const body = $("systems-body"); body.replaceChildren();
      list.slice(0, 50).forEach((s, i) => {
        const id = s.pwsid || s.pws_id || s.PWSID || "", nm = s.name || s.pws_name || id;
        const tr = el("tr");
        const r = el("input"); r.type = "radio"; r.name = "sys"; r.id = "sys-" + i;
        r.setAttribute("aria-label", t("source.systems_select", { name: nm }));
        r.addEventListener("change", () => selectSystem(s, nm, id));
        const link = s.source_url ? Object.assign(el("a", t("source.source_link")), { href: s.source_url, target: "_blank", rel: "noopener" }) : "";
        const src = el("div"); if (link) src.appendChild(link); src.appendChild(el("span", t("source.fetched", { time: fmtTime(s.fetched_at) }), "range"));
        tr.append(td(r, t("source.systems_cols.0")), td(nm, t("source.systems_cols.1")), td(id, t("source.systems_cols.2")),
          td(s.county || "", t("source.systems_cols.3")), td(s.population_served != null ? nf(s.population_served) : "", t("source.systems_cols.4"), "num"),
          td(s.system_type || "", t("source.systems_cols.5")), td(src, t("source.systems_cols.6")));
        body.appendChild(tr);
      });
      $("systems-result").hidden = false;
    } catch (e) { note.textContent = e.network || e.status === 404 || e.status === 503 ? t("source.systems_unreachable") : e.message; }
  }
  function selectSystem(s, nm, id) {
    state.system = s;
    $("f-name").value = nm; $("f-pws").value = id; $("f-county").value = s.county || "";
    $("f-pop").value = s.population_served != null ? s.population_served : 0;
    $("systems-note").textContent = t("source.systems_selected", { name: nm, pwsid: id });
  }

  function showProblems(problems) {
    const box = $("problems"); box.hidden = !problems.length;
    headRow("problems-head", t("source.problems_cols"));
    const body = $("problems-body"); body.replaceChildren();
    problems.forEach((p) => {
      const tr = el("tr");
      const c = t("source.problems_cols");
      tr.append(td(p.row == null ? "" : p.row, c[0]), td(p.line_id || "", c[1]), td(p.message || p.reason || JSON.stringify(p), c[2]));
      body.appendChild(tr);
    });
  }

  async function loadSynthetic() {
    const j = await (await api("/sample")).json();
    state.stub = !!j.stub;
    return { inventory: j.inventory, meta: { sourceName: "", sourceUrl: null, fetchedAt: null }, problems: [] };
  }
  async function loadReal(forId) {
    const id = forId || $("dataset-select").value, d = datasetById(id) || {};
    const j = await (await api("/datasets/" + encodeURIComponent(id) + "/load", { method: "POST" })).json();
    const inv = j.inventory || j;
    const problems = listOf(j.problems || j.unmapped || j.unmapped_rows || (j.report && (j.report.problems || j.report.unmapped)) || [], "rows");
    return {
      inventory: inv, problems: problems,
      meta: { sourceName: d.title || j.title || "", sourceUrl: d.source_url || j.source_url || null, fetchedAt: d.fetched_at || j.fetched_at || null },
    };
  }

  async function ingest(res) {
    state.inventory = res.inventory; state.meta = res.meta;
    if (res.stub) state.stub = true;
    showProblems(res.problems || []);
    const [risk, comp] = await Promise.all([
      postJson("/risk", state.inventory).then((r) => r.json()),
      postJson("/compliance", { inventory: state.inventory, as_of: $("as-of").value || undefined }).then((r) => r.json()),
    ]);
    const isSchool = {}; state.inventory.lines.forEach((l) => { isSchool[l.line_id] = !!l.is_school_or_childcare; });
    state.scores = risk.scores.slice().sort((a, b) => (isSchool[b.line_id] - isSchool[a.line_id]) || (b.p_lead - a.p_lead));
    state.report = comp.report;
    state.stub = !!(state.stub || risk.stub || comp.stub);
    if (!$("as-of").value) $("as-of").value = comp.report.as_of;
    state.loaded = true; syncCompact();
    updateBanner(); renderProvLines(); renderAll();
  }

  async function loadSelected() {
    if (state.busy) return false;
    state.busy = true; state.stub = false;
    setStatus(t("app.loading") + "...");
    try {
      const res = state.source === "real" ? await loadReal() : await loadSynthetic();
      await ingest(res);
      setStatus(t("source.loaded_ok", { name: state.inventory.system.name, n: nf(state.inventory.lines.length) }));
      return true;
    } catch (e) {
      setStatus(state.source === "real" ? t("source.load_failed_real", { reason: e.message }) : e.message, true);
      return false;
    } finally { state.busy = false; }
  }

  async function onUpload(ev) {
    ev.preventDefault();
    const f = $("f-file").files[0];
    if (!f) { setStatus(t("source.choose_file"), true); $("f-file").focus(); return; }
    const q = new URLSearchParams({
      name: $("f-name").value || t("source.upload_default_name"), pws_id: $("f-pws").value || t("source.upload_default_pws"),
      population_served: String(Math.max(0, parseInt($("f-pop").value, 10) || 0)),
    });
    if ($("f-county").value) q.set("county", $("f-county").value);
    try {
      const j = await (await api("/inventory/validate?" + q, { method: "POST", headers: { "Content-Type": "text/csv" }, body: await f.text() })).json();
      if (!j.inventory.lines.length) {
        showProblems(j.problems || []); setStatus(t("source.no_rows"), true); $("problems-h").focus(); return;
      }
      state.stub = false;
      await ingest({ inventory: j.inventory, meta: { sourceName: f.name, sourceUrl: null, fetchedAt: null }, problems: j.problems || [] });
      let msg = t("source.loaded_rows", { n: j.rows_read });
      if (j.rows_rejected) msg += " " + t("source.rows_skipped", { n: j.rows_rejected });
      setStatus(msg); goStep(1);
    } catch (e) { setStatus(e.message, true); }
  }

  async function startDemo() {
    const btn = $("btn-start"); btn.disabled = true;
    try {
      if (!state.source) setSource("synthetic");
      if (await loadSelected()) goStep(1);
    } finally { btn.disabled = false; }
  }

  // ---- classification of a line for drawing (mirrors the API summary rule) ---------------
  function matOf(l) {
    const s = [l.utility_side, l.customer_side];
    if (s.includes("lead")) return "lead";
    if (s.includes("galvanized_requiring_replacement")) return "grr";
    if (s.includes("unknown")) return "unknown";
    return "non_lead";
  }
  function streetOf(addr) {
    const s = String(addr || "").split(",")[0].replace(/^\s*\d+[A-Za-z]?(?:[-\/]\d+)?\s+/, "").trim();
    return s || t("map.street_unknown");
  }

  // ---- step 2: inventory -----------------------------------------------------------------
  function renderInventory() {
    const inv = state.inventory, r = state.report, c = r.counts;
    $("inv-system").textContent = [t("inventory.system_line", { name: inv.system.name, pwsid: inv.system.pws_id, n: nf(c.total) }),
      inv.system.county ? t("inventory.county", { county: inv.system.county }) : "",
      inv.system.population_served ? t("inventory.people", { n: nf(inv.system.population_served) }) : ""].filter(Boolean).join(". ") + ".";
    $("big-pct").textContent = Number(r.percent_unknown).toFixed(1) + "%";
    $("big-detail").textContent = t("inventory.big_detail", { unknown: nf(c.unknown), total: nf(c.total) });
    headRow("inv-head", t("inventory.cols"));
    const body = $("inv-body"); body.replaceChildren();
    const bar = $("matbar"); bar.replaceChildren();
    const parts = [];
    ["lead", "grr", "non_lead", "unknown"].forEach((k) => {
      const tr = el("tr"), th = el("th"); th.scope = "row";
      const sw = el("span", null, "swatch seg-" + k); th.append(sw, document.createTextNode(t("inventory.cats." + k)));
      th.dataset.label = t("inventory.cols.0");
      const share = c.total ? (100 * c[k] / c.total) : 0;
      tr.append(th, td(nf(c[k]), t("inventory.cols.1"), "num"), td(share.toFixed(1) + "%", t("inventory.cols.2"), "num"));
      body.appendChild(tr);
      if (c[k]) { const sp = el("span", null, "seg-" + k); sp.style.width = share + "%"; bar.appendChild(sp); }
      parts.push(t("inventory.cats." + k) + " " + c[k]);
    });
    bar.setAttribute("aria-label", t("inventory.bar_label") + ": " + parts.join(", "));
  }

  // ---- the street map ----------------------------------------------------------------------
  function buildMapData() {
    const rank = {}; state.scores.forEach((s, i) => { rank[s.line_id] = { i: i + 1, s: s }; });
    const by = new Map();
    state.inventory.lines.forEach((l) => {
      const st = streetOf(l.address); if (!by.has(st)) by.set(st, []);
      by.get(st).push({ l: l, mat: matOf(l), r: rank[l.line_id] || null });
    });
    const streets = Array.from(by.entries()).map(([name, items]) => {
      items.sort((a, b) => (a.r ? a.r.i : 1e9) - (b.r ? b.r.i : 1e9));
      const top = items.filter((x) => x.r && x.r.s.tier === "tier_1_inspect_first").length;
      return { name: name, items: items, top: top, unknown: items.filter((x) => x.mat === "unknown").length };
    }).sort((a, b) => b.top - a.top || b.unknown - a.unknown || b.items.length - a.items.length);
    return streets;
  }
  function markKind(it, mode) {
    if (mode === "tiers" && it.r) return TIER_SHAPE[it.r.s.tier] || "dot";
    return MAT_SHAPE[it.mat];
  }
  function drawMap(host, mode) {
    host.replaceChildren();
    if (!state.inventory) return;
    const all = buildMapData(), maxStreets = Number(t("map.max_streets")) || 16;
    const streets = all.slice(0, maxStreets);
    const W = Math.max(260, host.clientWidth || 600), cell = 22, pad = 11, gap = 28;
    const ncols = Math.max(1, Math.floor((W + gap) / (190 + gap)));
    const bw = (W - gap * (ncols - 1)) / ncols;
    const perRow = Math.max(3, Math.floor((bw - pad) / cell));
    const topN = Number(t("map.top_ringed")) || 10;
    const svg = sv("svg", { role: "img", width: W, height: 10, viewBox: "0 0 " + W + " 10" });
    const g = sv("g", {}, svg);
    const colY = new Array(ncols).fill(0);
    streets.forEach((st) => {
      const c = colY.indexOf(Math.min.apply(null, colY)), x0 = c * (bw + gap);
      let y = colY[c];
      const label = sv("text", { x: x0, y: y + 12, class: "street-label" }, g); label.textContent = st.name;
      const cnt = sv("text", { x: x0 + bw, y: y + 12, "text-anchor": "end", class: "street-count" }, g); cnt.textContent = st.items.length;
      sv("line", { x1: x0, x2: x0 + bw, y1: y + 18, y2: y + 18, class: "guide" }, g);
      y += 26;
      st.items.forEach((it, i) => {
        const cx = x0 + pad + (i % perRow) * cell, cy = y + Math.floor(i / perRow) * cell + 6;
        const kind = markKind(it, mode);
        const tier = it.r && mode === "tiers" ? it.r.s.tier : null;
        const col = tier ? (tier === "tier_3_standard_monitoring" ? "var(--muted)" : "var(--accent)") : (it.mat === "unknown" ? "var(--accent)" : "var(--ink)");
        const m = sv("g", { style: "color:" + col }, g);
        const what = [t("map.mark_" + it.mat)];
        if (tier) what.push(t("tiers." + tier + ".label"), t("map.mark_rank", { n: it.r.i }));
        if (it.l.is_school_or_childcare) what.push(t("map.mark_school"));
        sv("title", {}, m).textContent = t("map.mark_label", { id: it.l.line_id, address: it.l.address, what: what.join(", ") });
        shape(kind, m, cx, cy, 6.5);
        if (tier && it.r.i <= topN) { const ring = sv("g", { style: "color:var(--ink)" }, g); shape("ring", ring, cx, cy, 10); }
        if (it.l.is_school_or_childcare) sv("rect", { x: cx + 5, y: cy - 11, width: 5, height: 5, fill: "var(--ink)" }, g);
      });
      colY[c] = y + Math.ceil(st.items.length / perRow) * cell + 14;
    });
    let H = Math.max.apply(null, colY);
    const left = all.length - streets.length;
    if (left > 0) { const n = sv("text", { x: 0, y: H + 12, class: "street-count" }, g); n.textContent = t("map.more_streets", { n: left }); H += 22; }
    svg.setAttribute("height", H); svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    const t1 = state.scores.filter((s) => s.tier === "tier_1_inspect_first").length;
    const ttl = sv("title", {}); ttl.textContent = t("map.aria", { n: nf(state.inventory.lines.length), streets: all.length, t1: t1 });
    svg.prepend(ttl); svg.setAttribute("aria-label", ttl.textContent);
    host.appendChild(svg);
  }
  function drawLegend(host, mode) {
    host.replaceChildren();
    const add = (k, text, color) => {
      const s = el("span"); s.style.color = "var(--ink)";
      const ic = icon(k); ic.style.color = color || "var(--ink)"; s.append(ic, document.createTextNode(text)); host.appendChild(s);
    };
    if (mode === "tiers") {
      Object.keys(TIER_SHAPE).forEach((k) => add(TIER_SHAPE[k], t("tiers." + k + ".label"), k === "tier_3_standard_monitoring" ? "var(--muted)" : "var(--accent)"));
      add("ring", t("map.legend_top", { n: t("map.top_ringed") }));
      add("square", t("map.mark_lead")); add("square-hatch", t("map.mark_grr")); add("dash", t("map.mark_non_lead"));
    } else {
      ["lead", "grr", "non_lead"].forEach((k) => add(MAT_SHAPE[k], t("map.mark_" + k)));
      add("unknown", t("map.mark_unknown"), "var(--accent)");
    }
    const sc = state.inventory && state.inventory.lines.some((l) => l.is_school_or_childcare);
    if (sc) { const s = el("span"); const ic = sv("svg", { viewBox: "0 0 16 16", "aria-hidden": "true" }); sv("rect", { x: 5, y: 5, width: 6, height: 6, fill: "var(--ink)" }, ic); s.append(ic, document.createTextNode(t("map.mark_school"))); host.appendChild(s); }
  }
  function renderMaps() {
    if (state.step === 1) { drawMap($("map-2"), "material"); drawLegend($("legend-2"), "material"); }
    if (state.step === 2) { drawMap($("map-3"), "tiers"); drawLegend($("legend-3"), "tiers"); }
  }

  // ---- step 3: ranking -----------------------------------------------------------------------
  function rangeBar(s) {
    const w = el("span", null, "rangebar"); w.setAttribute("aria-hidden", "true");
    const sp = el("span", null, "span"); sp.style.left = (s.p_low * 100) + "%"; sp.style.width = Math.max(1, (s.p_high - s.p_low) * 100) + "%";
    const dot = el("span", null, "dot"); dot.style.left = (s.p_lead * 100) + "%";
    w.append(sp, dot); return w;
  }
  function renderRisk() {
    const kind = provKind(), scores = state.scores;
    const note = [scores.length ? scores[0].caveat : "", kind !== "synthetic" ? t("inspect.ranking_note_real") : "",
      state.inventory.lines.some((l) => l.is_school_or_childcare) ? t("inspect.school_first") : ""].filter(Boolean).join(" ");
    $("rank-note").textContent = note;
    const cnt = { tier_1_inspect_first: 0, tier_2_inspect_soon: 0, tier_3_standard_monitoring: 0 };
    scores.forEach((s) => { if (s.tier in cnt) cnt[s.tier]++; });
    $("tier-counts").textContent = t("inspect.tier_counts", { t1: cnt.tier_1_inspect_first, t2: cnt.tier_2_inspect_soon, t3: cnt.tier_3_standard_monitoring });
    headRow("risk-head", t("inspect.cols"));
    const addr = {}, school = {};
    state.inventory.lines.forEach((l) => { addr[l.line_id] = l.address; school[l.line_id] = l.is_school_or_childcare; });
    const preview = Number(t("inspect.preview_rows")) || 12;
    const rows = state.showAll ? scores : scores.slice(0, preview);
    const body = $("risk-body"); body.replaceChildren();
    const cols = t("inspect.cols");
    rows.forEach((s, i) => {
      const tr = el("tr");
      const a = el("div", addr[s.line_id] || ""); if (school[s.line_id]) { const sc = el("span", null, "tag-school"); sc.appendChild(document.createTextNode(t("inspect.school"))); a.appendChild(sc); }
      const est = el("div"); est.appendChild(el("strong", pct(s.p_lead)));
      const rg = el("span", t("inspect.range_text", { lo: pct(s.p_low), hi: pct(s.p_high) }), "range");
      est.append(rg, rangeBar(s)); est.setAttribute("aria-label", t("inspect.range_aria", { p: pct(s.p_lead), lo: pct(s.p_low), hi: pct(s.p_high) }));
      const why = el("ul", null, "why");
      (s.top_factors || []).slice(0, 3).forEach((f) => {
        const li = el("li"); li.appendChild(document.createTextNode(f.note || f.feature)); why.appendChild(li);
      });
      if (!why.children.length) why.appendChild(el("li", t("inspect.no_factors")));
      const tierPill = pill(TIER_SHAPE[s.tier] || "dot", t("tiers." + s.tier + ".label"), s.tier === "tier_1_inspect_first" ? "top" : (s.tier === "tier_2_inspect_soon" ? "solid" : "hollow"));
      tr.append(td(el("span", String(i + 1), "rank-n"), cols[0]), td(s.line_id, cols[1]), td(a, cols[2]), td(tierPill, cols[3]), td(est, cols[4]), td(why, cols[5]));
      body.appendChild(tr);
    });
    if (!scores.length) { const tr = el("tr"), c = td(t("inspect.empty")); c.colSpan = 6; tr.appendChild(c); body.appendChild(tr); }
    const btn = $("btn-risk-all");
    btn.hidden = scores.length <= preview;
    btn.textContent = state.showAll ? t("inspect.show_top", { n: preview }) : t("inspect.show_all", { n: scores.length });
    btn.setAttribute("aria-expanded", String(state.showAll));
  }

  // ---- step 4: compliance ---------------------------------------------------------------------
  function daysText(f, asOf) {
    if (!f.due_date || !asOf) return "";
    const d = Math.round((new Date(f.due_date + "T00:00:00") - new Date(asOf + "T00:00:00")) / 86400000);
    return d >= 0 ? t("comply.days", { n: nf(d) }) : t("comply.days_past", { n: nf(-d) });
  }
  function findingTable(list, unverified, caption) {
    if (!list.length) return el("p", t(unverified ? "comply.none_unverified" : "comply.none_verified"), "note");
    const tbl = el("table", null, "resp comp" + (unverified ? " unv" : ""));
    const cap = el("caption", caption, "sr-only"); tbl.appendChild(cap);
    const thead = el("thead"), hr = el("tr"); t("comply.cols").forEach((h) => { const th = el("th", h); th.scope = "col"; hr.appendChild(th); });
    thead.appendChild(hr); tbl.appendChild(thead);
    const body = el("tbody"), cols = t("comply.cols");
    list.forEach((f) => {
      const tr = el("tr");
      const req = el("div"); req.append(el("strong", f.title), el("div", f.detail, "range"));
      const st = pill(STATUS_SHAPE[f.status] || "ask", t("status." + f.status + ".label") || f.status, unverified ? "hollow" : (f.status === "overdue" ? "top" : ""));
      const due = el("div"); due.appendChild(document.createTextNode(fmtDate(f.due_date)));
      const dt = daysText(f, state.report.as_of); if (dt) due.appendChild(el("span", dt, "range"));
      const src = el("div", null, "cite"); src.appendChild(document.createTextNode(f.citation));
      if (f.source_url) { const a = el("a", t("comply.source_link")); a.href = f.source_url; a.target = "_blank"; a.rel = "noopener"; src.append(el("br"), a); }
      src.appendChild(el("span", f.verified ? t("comply.verified_yes") : t("comply.not_confirmed"), "range"));
      tr.append(td(req, cols[0]), td(st, cols[1]), td(due, cols[2]), td(f.action || "", cols[3]), td(src, cols[4]));
      body.appendChild(tr);
    });
    tbl.appendChild(body); return tbl;
  }
  function renderMonth() {
    const r = state.report, ol = $("month-list"); ol.replaceChildren();
    const open = r.findings.filter((f) => f.verified && ["overdue", "due", "needs_info"].includes(f.status));
    const rankOf = (f) => (f.status === "overdue" ? 0 : 1);
    open.sort((a, b) => rankOf(a) - rankOf(b) || String(a.due_date || "9999").localeCompare(String(b.due_date || "9999")));
    open.slice(0, 3).forEach((f) => {
      ol.appendChild(el("li", f.due_date ? t("month.deadline_item", { title: f.title, action: f.action || "", date: fmtDate(f.due_date) }).replace("  ", " ") : f.title + ". " + (f.action || "")));
    });
    const t1 = state.scores.filter((s) => s.tier === "tier_1_inspect_first");
    const first = (t1.length ? t1 : state.scores).slice(0, Number(t("map.top_ringed")) || 10);
    if (first.length) {
      const ids = first.slice(0, 3).map((s) => s.line_id).join(", ");
      const more = first.length > 3 ? " " + t("month.ids_more", { n: first.length - 3 }) : "";
      ol.appendChild(el("li", t("month.inspect_item", { k: first.length, ids: ids + more })));
    }
    if (r.counts.unknown) ol.appendChild(el("li", t("month.unknown_item", { n: nf(r.counts.unknown) })));
    const unv = r.findings.filter((f) => !f.verified);
    if (unv.length) ol.appendChild(el("li", t("month.confirm_item", { titles: unv.map((f) => f.title).join(", ") })));
    if (!ol.children.length) ol.appendChild(el("li", t("month.nothing")));
  }
  function renderCompliance() {
    const r = state.report;
    $("verified-wrap").replaceChildren(findingTable(r.findings.filter((f) => f.verified), false, t("comply.verified_caption")));
    $("unverified-wrap").replaceChildren(findingTable(r.findings.filter((f) => !f.verified), true, t("comply.unverified_caption")));
    $("disclaimer").textContent = r.disclaimer || "";
    renderMonth();
  }

  function renderCaveats() {
    const ul = $("caveat-list"); ul.replaceChildren();
    C.caveats.items.forEach((s) => ul.appendChild(el("li", s)));
  }
  function renderAll() { renderInventory(); renderRisk(); renderCompliance(); renderMaps(); }

  async function refreshCompliance() {
    try {
      const asOf = $("as-of").value;
      const j = await (await postJson("/compliance", { inventory: state.inventory, as_of: asOf || undefined })).json();
      state.report = j.report; state.stub = !!(state.stub || j.stub);
      updateBanner(); renderInventory(); renderCompliance();
      setStatus(t("comply.updated", { date: fmtDate(state.report.as_of) }));
    } catch (e) { setStatus(e.message, true); }
  }
  async function exportCsv(path, name, body) {
    try { download(name, await (await postJson(path, body)).text()); }
    catch (e) { setStatus(e.message, true); }
  }

  // ---- tabs ------------------------------------------------------------------------------------
  function syncCompact() { document.body.classList.toggle("running", state.tab === "system" && state.loaded); }
  function setTab(name, focus) {
    state.tab = name;
    document.querySelectorAll("[role=tab]").forEach((b) => {
      const on = b.dataset.tab === name;
      b.setAttribute("aria-selected", String(on)); b.tabIndex = on ? 0 : -1;
      if (on && focus) b.focus();
    });
    $("tab-lookup").hidden = name !== "lookup"; $("tab-system").hidden = name !== "system";
    syncCompact(); updateBanner();
    if (name === "system" && state.loaded) renderMaps();
  }
  function wireTabs() {
    const tabs = Array.from(document.querySelectorAll("[role=tab]"));
    tabs.forEach((b, i) => {
      b.addEventListener("click", () => setTab(b.dataset.tab));
      b.addEventListener("keydown", (ev) => {
        const k = ev.key; let j = null;
        if (k === "ArrowRight") j = (i + 1) % tabs.length; else if (k === "ArrowLeft") j = (i + tabs.length - 1) % tabs.length;
        else if (k === "Home") j = 0; else if (k === "End") j = tabs.length - 1;
        if (j !== null) { ev.preventDefault(); setTab(tabs[j].dataset.tab, true); }
      });
    });
  }

  // ---- parent and child care lookup ------------------------------------------------------------
  const SUFFIX = { street: "st", avenue: "ave", road: "rd", drive: "dr", lane: "ln", boulevard: "blvd", court: "ct", place: "pl", north: "n", south: "s", east: "e", west: "w" };
  function normAddr(s) {
    return String(s || "").toLowerCase().replace(/[^a-z0-9\s]/g, " ").split(/\s+/).filter(Boolean).map((w) => SUFFIX[w] || w);
  }
  function findAddress(query, lines) {
    const q = normAddr(query);
    if (!q.length) return [];
    const out = [];
    lines.forEach((l) => {
      const a = normAddr(l.address);
      if (!q.every((w) => a.includes(w))) return;
      const exact = a.length === q.length ? 0 : 1;
      out.push({ l: l, score: exact * 100 + Math.abs(a.length - q.length) });
    });
    out.sort((x, y) => x.score - y.score);
    return out.slice(0, 6).map((x) => x.l);
  }
  function setLookupData(inv, meta, stub) {
    state.lookup = { inventory: inv, meta: meta, stub: !!stub };
    const kind = inv.system.provenance, n = nf(inv.lines.length), p = $("lookup-data");
    p.textContent = kind === "synthetic" ? t("lookup.data_synth", { n: n })
      : kind === "public_record" ? t("lookup.data_real", { n: n, source: meta.sourceName || t("provenance.public_note"), time: fmtTime(meta.fetchedAt) })
      : t("lookup.data_supplied", { n: n });
    $("lookup-synth").hidden = kind === "synthetic";
    if (state.tab === "lookup") updateBanner();
  }
  async function initLookupData() {
    const p = $("lookup-data"); p.textContent = t("lookup.data_loading");
    $("lookup-synth").hidden = false;
    if (state.datasetsOk) {
      try {
        const res = await loadReal(String(state.datasets[0].id));
        setLookupData(res.inventory, res.meta, false);
        return;
      } catch (e) { /* fall through to the plain message */ }
    }
    p.textContent = t("lookup.data_none");
  }
  async function useSyntheticLookup() {
    try { const r = await loadSynthetic(); setLookupData(r.inventory, r.meta, state.stub); }
    catch (e) { $("lookup-data").textContent = e.message; }
  }
  function clearLookupResult() {
    $("lookup-card").hidden = true; $("lookup-letter").hidden = true; $("lookup-matches").hidden = true;
    $("lookup-note").replaceChildren(); $("lookup-matches").replaceChildren();
  }
  function lookupNote(text, art) {
    const box = $("lookup-note"); box.replaceChildren();
    if (art) { const a = el("div", null, "art art-side"); a.dataset.art = art; a.setAttribute("aria-hidden", "true"); box.appendChild(a); loadArt(); }
    box.appendChild(el("p", text)); box.focus();
  }
  function onLookup(ev) {
    ev.preventDefault(); clearLookupResult();
    const q = $("lookup-q").value.trim();
    if (!q) { lookupNote(t("lookup.empty_query")); return; }
    if (!state.lookup) { lookupNote(t("lookup.no_data")); return; }
    const hits = findAddress(q, state.lookup.inventory.lines);
    if (!hits.length) { lookupNote(t("lookup.not_found"), "empty-state"); return; }
    if (hits.length === 1) { showResult(hits[0]); return; }
    lookupNote(t("lookup.pick", { n: hits.length }));
    const ul = $("lookup-matches"); ul.hidden = false;
    hits.forEach((l) => {
      const li = el("li"), b = el("button", t("lookup.match_label", { address: l.address, id: l.line_id }));
      b.type = "button"; b.addEventListener("click", () => showResult(l)); li.appendChild(b); ul.appendChild(li);
    });
  }
  function showResult(l) {
    const inv = state.lookup.inventory, meta = state.lookup.meta, mat = matOf(l);
    $("lookup-matches").hidden = true; $("lookup-note").replaceChildren();
    $("rcard-h").textContent = t("lookup.found_title", { address: l.address });
    const rec = $("rcard-record"); rec.replaceChildren(); rec.appendChild(icon(MAT_SHAPE[mat], "recicon")); rec.appendChild(document.createTextNode(t("lookup.record." + mat)));
    $("rcard-help").textContent = t("lookup.record_help." + mat);
    $("rcard-flag").textContent = t(l.is_school_or_childcare ? "lookup.school_flag" : "lookup.no_flag");
    const facts = $("rcard-facts"); facts.replaceChildren();
    const fact = (txt) => facts.appendChild(el("li", txt));
    fact(t("lookup.sides", { u: t("inventory.cats." + sideKey(l.utility_side)), c: t("inventory.cats." + sideKey(l.customer_side)) }));
    fact(t(l.verified ? "lookup.verified_yes" : "lookup.verified_no"));
    if (l.install_year) fact(t("lookup.install_year", { y: l.install_year }));
    if (l.year_built) fact(t("lookup.built_year", { y: l.year_built }));
    if (l.source) fact(t("lookup.line_source", { s: l.source }));
    const src = $("rcard-source"); src.replaceChildren();
    if (inv.system.provenance === "public_record") {
      src.appendChild(document.createTextNode(t("lookup.source_line", { source: meta.sourceName || t("lookup.source_unknown"), time: fmtTime(meta.fetchedAt) }) + " "));
      if (meta.sourceUrl) { const a = el("a", t("source.source_link")); a.href = meta.sourceUrl; a.target = "_blank"; a.rel = "noopener"; src.appendChild(a); }
    }
    const pl = $("prov-lookup"); pl.replaceChildren();
    const kind = inv.system.provenance; pl.appendChild(el("span", t("provenance." + kind), "prov-tag")).dataset.kind = kind;
    pl.appendChild(document.createTextNode(t("provenance." + (kind === "synthetic" ? "synthetic_note" : kind === "public_record" ? "public_note" : "supplied_note"))));
    $("lookup-card").hidden = false;
    buildLetter(l, inv);
    $("rcard-h").focus({ preventScroll: true }); $("lookup-card").scrollIntoView({ block: "start" });
  }
  const sideKey = (m) => (m === "galvanized_requiring_replacement" ? "grr" : m);
  function mailto() {
    const subject = $("letter-text").dataset.subject || "";
    $("letter-mail").href = "mailto:?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent($("letter-text").value);
  }
  function buildLetter(l, inv) {
    const ta = $("letter-text");
    ta.value = t("lookup.letter_body", { address: l.address, system: inv.system.name });
    ta.dataset.subject = t("lookup.letter_subject", { address: l.address });
    $("letter-copied").textContent = ""; mailto();
    $("lookup-letter").hidden = false;
  }
  async function copyLetter() {
    const ta = $("letter-text"), out = $("letter-copied");
    try { await navigator.clipboard.writeText(ta.value); out.textContent = t("lookup.copied"); }
    catch (e) { ta.focus(); ta.select(); out.textContent = t("lookup.copy_failed"); }
  }
  function renderUrgency() {
    const deadline = t("urgency.deadline_iso");
    const days = Math.round((new Date(deadline + "T00:00:00") - new Date(new Date().toDateString())) / 86400000);
    $("urgency-deadline").textContent = days >= 0 ? t("urgency.deadline", { date: fmtDate(deadline), n: nf(days) }) : t("urgency.deadline_past", { date: fmtDate(deadline), n: nf(-days) });
    $("urgency-sampling").textContent = t("urgency.sampling");
    $("urgency-cite").textContent = t("urgency.cite");
    const a = $("epa-link"); a.textContent = t("lookup.epa_text"); a.href = t("lookup.epa_url"); $("epa-note").textContent = t("lookup.epa_note");
  }

  // ---- init ------------------------------------------------------------------------------------
  async function init() {
    C = await (await fetch("content.json")).json();
    applyContent(); buildSteps(); renderCaveats();
    $("f-name").value = t("source.upload_default_name"); $("f-pws").value = t("source.upload_default_pws");
    renderSteps(); goStep(0, true);
    loadArt();
    $("btn-start").addEventListener("click", startDemo);
    $("source-form").addEventListener("submit", async (ev) => { ev.preventDefault(); if (await loadSelected()) goStep(1); });
    $("src-real").addEventListener("change", () => setSource("real"));
    $("src-synth").addEventListener("change", () => setSource("synthetic"));
    $("dataset-select").addEventListener("change", showDatasetMeta);
    $("systems-form").addEventListener("submit", searchSystems);
    $("upload-form").addEventListener("submit", onUpload);
    $("btn-risk-all").addEventListener("click", () => { state.showAll = !state.showAll; renderRisk(); });
    $("btn-comp").addEventListener("click", refreshCompliance);
    $("btn-risk-csv").addEventListener("click", () => exportCsv("/export/risk.csv", "inspection_priority.csv", state.inventory));
    $("btn-comp-csv").addEventListener("click", () => exportCsv("/export/findings.csv", "compliance_checklist.csv", { inventory: state.inventory, as_of: $("as-of").value || undefined }));
    let rt; window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { if (state.loaded) renderMaps(); }, 150); });
    wireTabs(); renderUrgency();
    $("lookup-form").addEventListener("submit", onLookup);
    $("lookup-synth").addEventListener("click", useSyntheticLookup);
    $("letter-copy").addEventListener("click", copyLetter);
    $("letter-text").addEventListener("input", mailto);
    await loadDatasets();
    await initLookupData();
  }
  init().catch((e) => { setStatus(String(e && e.message || e), true); });
})();
