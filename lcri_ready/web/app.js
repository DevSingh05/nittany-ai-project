"use strict";
// LCRI-Ready UI. Plain JS, no build. All server text is inserted with textContent (never innerHTML).
(function () {
  const $ = (id) => document.getElementById(id);
  const API = "/api/lcri";
  const state = { inventory: null, scores: [], showAll: false, stub: false, synthetic: false, report: null };
  const PREVIEW_ROWS = 25;

  const TIER = {
    tier_1_inspect_first: ["t-1", "▲ Inspect first"],
    tier_2_inspect_soon: ["t-2", "◆ Inspect soon"],
    tier_3_standard_monitoring: ["t-3", "● Standard monitoring"],
  };
  const STATUS = {
    met: ["s-met", "✓ Met"],
    due: ["s-due", "● Due"],
    overdue: ["s-overdue", "✖ Overdue"],
    not_applicable: ["s-not_applicable", "– Not applicable"],
    needs_info: ["s-needs_info", "? Needs information"],
    unverified_rule: ["s-unverified_rule", "? Rule not confirmed"],
  };

  function setStatus(msg, isError) {
    const el = $("status");
    el.textContent = msg;
    el.classList.toggle("error", !!isError);
  }

  function el(tag, text, cls) {
    const e = document.createElement(tag);
    if (text !== undefined && text !== null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  }
  function cell(content, cls) {
    const td = el("td");
    if (content instanceof Node) td.appendChild(content); else td.textContent = content == null ? "" : String(content);
    if (cls) td.className = cls;
    return td;
  }
  function pill(map, key) {
    const m = map[key] || ["s-needs_info", String(key)];
    return el("span", m[1], "pill " + m[0]);
  }
  function fmtDate(iso) {
    if (!iso) return "No date";
    const d = new Date(iso + "T00:00:00");
    return d.toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" });
  }
  const pct = (x) => Math.round(x * 100) + "%";

  function updateBanner() {
    const show = state.stub || state.synthetic;
    $("banner").hidden = !show;
    $("stub-badge").hidden = !state.stub;
    $("stub-note").hidden = !state.stub;
  }

  async function api(path, opts) {
    let res;
    try { res = await fetch(API + path, opts); }
    catch (e) { throw new Error("Could not reach the server. Is it running?"); }
    if (!res.ok) {
      let msg = "The server returned an error (" + res.status + ").";
      try { const j = await res.json(); if (j.detail) msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail); } catch (e) { /* keep default */ }
      throw new Error(msg);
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

  // ---- section 1: load -------------------------------------------------------------
  function showProblems(problems) {
    const box = $("problems"), body = $("problems-body");
    body.replaceChildren();
    box.hidden = problems.length === 0;
    problems.forEach((p) => {
      const tr = el("tr");
      tr.append(cell(p.row == null ? "" : p.row), cell(p.line_id || ""), cell(p.message));
      body.appendChild(tr);
    });
  }

  async function loadInventory(inv, stub, synthetic, problems) {
    state.inventory = inv; state.stub = !!stub; state.synthetic = !!synthetic;
    showProblems(problems || []);
    renderSummary();
    updateBanner();
    await Promise.all([refreshRisk(), refreshCompliance()]);
  }

  async function onSample() {
    setStatus("Loading the sample...");
    try {
      const j = await (await api("/sample")).json();
      await loadInventory(j.inventory, j.stub, j.show_synthetic_banner, []);
      setStatus("Sample loaded: " + j.inventory.lines.length + " service lines.");
    } catch (e) { setStatus(e.message, true); }
  }

  async function onUpload(ev) {
    ev.preventDefault();
    const f = $("f-file").files[0];
    if (!f) { setStatus("Choose a CSV file first.", true); $("f-file").focus(); return; }
    setStatus("Checking " + f.name + "...");
    const q = new URLSearchParams({
      name: $("f-name").value || "Uploaded water system", pws_id: $("f-pws").value || "UPLOAD",
      population_served: String(Math.max(0, parseInt($("f-pop").value, 10) || 0)),
    });
    if ($("f-county").value) q.set("county", $("f-county").value);
    try {
      const j = await (await api("/inventory/validate?" + q, { method: "POST", headers: { "Content-Type": "text/csv" }, body: await f.text() })).json();
      if (!j.inventory.lines.length) {
        showProblems(j.problems);
        setStatus("No usable rows were found. See the list of problems below.", true);
        $("problems-h").focus();
        return;
      }
      await loadInventory(j.inventory, false, j.show_synthetic_banner, j.problems);
      let msg = "Loaded " + j.rows_read + " lines.";
      if (j.rows_rejected) msg += " " + j.rows_rejected + " rows were skipped; see the list below.";
      setStatus(msg);
    } catch (e) { setStatus(e.message, true); }
  }

  // ---- section 2: summary ----------------------------------------------------------
  function summarize(inv) {
    const c = { lead: 0, grr: 0, non_lead: 0, unknown: 0, total: inv.lines.length };
    inv.lines.forEach((l) => {
      const s = [l.utility_side, l.customer_side];
      if (s.includes("unknown")) c.unknown++;
      else if (s.includes("lead")) c.lead++;
      else if (s.includes("galvanized_requiring_replacement")) c.grr++;
      else c.non_lead++;
    });
    return c;
  }
  function renderSummary() {
    const inv = state.inventory, c = summarize(inv);
    $("sec-summary").hidden = false;
    $("summary-system").textContent = inv.system.name + " (" + inv.system.pws_id + "), " + c.total + " service lines.";
    const rows = [["Lead", c.lead], ["Galvanized requiring replacement", c.grr], ["Non-lead", c.non_lead], ["Unknown material", c.unknown]];
    const body = $("summary-body"); body.replaceChildren();
    rows.forEach(([n, v]) => {
      const tr = el("tr");
      const th = el("th", n); th.scope = "row";
      tr.append(th, cell(v), cell(c.total ? (100 * v / c.total).toFixed(1) + "%" : "0%"));
      body.appendChild(tr);
    });
    const p = c.total ? (100 * c.unknown / c.total).toFixed(1) : "0.0";
    $("summary-unknown").textContent = p + "% of your lines have an unknown material. Unknown lines are the ones to work on first: each needs to be identified by records or inspection.";
  }

  // ---- section 3: risk -------------------------------------------------------------
  async function refreshRisk() {
    try {
      const j = await (await postJson("/risk", state.inventory)).json();
      state.scores = j.scores.slice().sort((a, b) => b.p_lead - a.p_lead);
      if (j.stub) { state.stub = true; updateBanner(); }
      $("sec-risk").hidden = false;
      renderRisk();
    } catch (e) { setStatus(e.message, true); }
  }
  function renderRisk() {
    const addr = {};
    state.inventory.lines.forEach((l) => { addr[l.line_id] = l.address; });
    const body = $("risk-body"); body.replaceChildren();
    const rows = state.showAll ? state.scores : state.scores.slice(0, PREVIEW_ROWS);
    rows.forEach((s, i) => {
      const tr = el("tr");
      const range = pct(s.p_low) + " to " + pct(s.p_high);
      const est = el("span", pct(s.p_lead));
      est.append(el("span", " (" + range + ")", "range"));
      const why = el("ul");
      why.style.margin = "0"; why.style.paddingLeft = "1.1rem";
      (s.top_factors || []).slice(0, 3).forEach((f) => why.appendChild(el("li", f.note || f.feature)));
      tr.append(cell(i + 1), cell(s.line_id), cell(addr[s.line_id] || ""), cell(pill(TIER, s.tier)), cell(est), cell(why));
      body.appendChild(tr);
    });
    const btn = $("btn-risk-all");
    btn.hidden = state.scores.length <= PREVIEW_ROWS;
    btn.textContent = state.showAll ? "Show top " + PREVIEW_ROWS + " only" : "Show all " + state.scores.length + " lines";
    btn.setAttribute("aria-expanded", String(state.showAll));
    if (!state.scores.length) {
      const tr = el("tr"), td = cell("No unknown lines to rank.");
      td.colSpan = 6; tr.appendChild(td); body.appendChild(tr);
    }
  }

  // ---- section 4: compliance -------------------------------------------------------
  async function refreshCompliance() {
    const asOf = $("as-of").value;
    try {
      const body = { inventory: state.inventory };
      if (asOf) body.as_of = asOf;
      const j = await (await postJson("/compliance", body)).json();
      state.report = j.report;
      if (!asOf) $("as-of").value = j.report.as_of;
      if (j.stub) { state.stub = true; updateBanner(); }
      $("sec-comp").hidden = false;
      renderCompliance();
    } catch (e) { setStatus(e.message, true); }
  }
  function renderCompliance() {
    const body = $("comp-body"); body.replaceChildren();
    state.report.findings.forEach((f) => {
      const tr = el("tr");
      const req = el("div"); req.append(el("strong", f.title), el("div", f.detail, "range"));
      const src = el("div"); src.append(document.createTextNode(f.citation));
      if (!f.verified) src.append(el("div", "Not confirmed against the official text", "range"));
      tr.append(cell(req), cell(pill(STATUS, f.status)), cell(fmtDate(f.due_date)), cell(f.action || ""), cell(src));
      body.appendChild(tr);
    });
    setStatus("Results updated as of " + fmtDate(state.report.as_of) + ".");
  }

  // ---- wiring ----------------------------------------------------------------------
  async function exportCsv(path, name, body) {
    try { download(name, await (await postJson(path, body)).text()); setStatus("Downloaded " + name + "."); }
    catch (e) { setStatus(e.message, true); }
  }
  $("upload-form").addEventListener("submit", onUpload);
  $("btn-sample").addEventListener("click", onSample);
  $("btn-risk-all").addEventListener("click", () => { state.showAll = !state.showAll; renderRisk(); });
  $("btn-comp").addEventListener("click", refreshCompliance);
  $("btn-risk-csv").addEventListener("click", () => exportCsv("/export/risk.csv", "inspection_priority.csv", state.inventory));
  $("btn-comp-csv").addEventListener("click", () => exportCsv("/export/findings.csv", "compliance_checklist.csv",
    { inventory: state.inventory, as_of: $("as-of").value || undefined }));
})();
