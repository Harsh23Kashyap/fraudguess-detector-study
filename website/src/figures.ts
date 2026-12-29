import { budgetCards, budgetLabel, detectorName, fmtRate, shareLabel, type StudyData } from "./data";

const SVG = "http://www.w3.org/2000/svg";

// The signature: every planted card of the primary cell, one square each, a replicate per row.
export function renderLedgers(data: StudyData): void {
  const primary = data.cases[0];
  document.querySelectorAll<HTMLElement>("[data-ledger]").forEach((host) => {
    const det = host.dataset.ledger!;
    host.innerHTML = "";
    for (const row of primary.per_replicate) {
      // one element per replicate: the row's squares are a CSS mask, the missed share an ink fill
      const r = document.createElement("span");
      r.className = "lr";
      r.style.setProperty("--m", String(Math.round(row[`${det}_miss1000`])));
      r.style.setProperty("--n", String(row.planted));
      host.appendChild(r);
    }
  });
}

export function renderMicrocluster(data: StudyData): void {
  const host = document.querySelector<HTMLElement>("[data-microcluster]");
  if (!host) return;
  host.innerHTML = "";
  const m = data.baseline.attack_microcluster;
  for (let i = 0; i < m.size; i++) {
    const sq = document.createElement("i");
    if (i < m.labelled_1) sq.className = "is-attack";
    host.appendChild(sq);
  }
  const ghost = document.createElement("i");
  ghost.className = "is-paper";
  host.appendChild(ghost);
}

function el(tag: string, attrs: Record<string, string | number>, text?: string): SVGElement {
  const e = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  if (text !== undefined) e.textContent = text;
  return e;
}

// Miss rate at top 1000 on the primary cell, one row per detector, the cluster bootstrap interval as a bar.
// Drawn at the host's own width (1 unit = 1 px); under 640 px each label sits above its row.
export function renderPrimaryChart(data: StudyData): void {
  const host = document.querySelector<HTMLElement>("[data-primary-chart]");
  if (!host) return;
  const c = data.cases[0];
  const order = ["iforest", "ecod", "iforest_diag", "mccatch", "region_rule"];
  const W = Math.max(320, Math.min(1280, Math.round(host.clientWidth) || 1280)), narrow = W < 640;
  const rowH = narrow ? 52 : 60, top = narrow ? 32 : 24, left = narrow ? 8 : 400, right = narrow ? 24 : 64, H = top + order.length * rowH + 64;
  const x = (v: number) => left + v * (W - left - right);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, class: "chart__svg", focusable: "false" });
  for (const t of narrow ? [0, 0.5, 1] : [0, 0.25, 0.5, 0.75, 1]) {
    svg.appendChild(el("line", { x1: x(t), x2: x(t), y1: top - 8, y2: H - 56, class: "chart__grid" }));
    svg.appendChild(el("text", { x: x(t), y: H - 32, class: "chart__tick", "text-anchor": t === 0 && narrow ? "start" : t === 1 && narrow ? "end" : "middle" }, t.toFixed(2)));
  }
  svg.appendChild(el("text", { x: x(1), y: H - 4, class: "chart__axis", "text-anchor": "end" }, "share of planted cards outside the top 1000"));
  order.forEach((d, i) => {
    const s = c.scores[`${d}_miss1000`];
    const y = top + i * rowH + (narrow ? rowH - 16 : rowH / 2);
    svg.appendChild(el("text", narrow ? { x: left, y: y - 20, class: "chart__label" } : { x: 0, y: y + 6, class: "chart__label" }, detectorName(d)));
    svg.appendChild(el("rect", { x: x(s.cluster_boot[0]) - 1, y: y - 6, width: Math.max(2, x(s.cluster_boot[1]) - x(s.cluster_boot[0]) + 2), height: 12, rx: 6, class: "chart__ci" }));
    svg.appendChild(el("circle", { cx: x(s.rate), cy: y, r: narrow ? 7 : 9, class: d === "mccatch" || d === "iforest" ? "chart__dot is-key" : "chart__dot" }));
    svg.appendChild(el("text", { x: s.rate > 0.8 ? x(s.rate) - 16 : x(s.rate) + 16, y: y + 6, class: "chart__val", "text-anchor": s.rate > 0.8 ? "end" : "start" }, fmtRate(s.rate)));
  });
  host.innerHTML = "";
  host.appendChild(svg);
  if (!host.dataset.watch) {
    host.dataset.watch = "1";
    let lastW = host.clientWidth;
    new ResizeObserver(() => { if (Math.abs(host.clientWidth - lastW) > 24) { lastW = host.clientWidth; renderPrimaryChart(data); } }).observe(host);
  }
}

interface Bar { label: string; value: number; of: number; key?: boolean; }

function bars(rows: Bar[]): string {
  return `<div class="mini__bars">${rows.map((r) => `<div class="mini__row"><span class="mini__label">${r.label}</span>
    <span class="mini__track"><span class="mini__fill${r.key ? " is-key" : ""}" style="--w:${(100 * r.value) / r.of}%"></span></span>
    <span class="mini__val">${r.of === 1 ? fmtRate(r.value) : `${Math.round(r.value).toLocaleString("en-US")} of ${r.of.toLocaleString("en-US")}`}</span></div>`).join("")}</div>`;
}

// Small still charts under the four findings, each drawn from the same projected cells.
export function renderMinis(data: StudyData): void {
  const byId = (id: string) => data.cases.find((c) => c.id === id)!;
  const mgd = byId("mgd-40-g20");
  const charts: Record<string, string> = {
    mgd: bars([
      { label: "Isolation Forest", value: mgd.scores.iforest_miss1000.misses, of: mgd.planted_cards },
      { label: "McCatch", value: mgd.scores.mccatch_miss1000.misses, of: mgd.planted_cards, key: true },
    ]),
    jitter: bars(data.amendment2.jitter.map((c) => ({ label: c.jitter ? `Jitter up to ${c.jitter} s` : "No jitter", value: c.rates.mccatch["f0.01"].rate, of: 1, key: c.jitter >= 5 }))),
    null: bars([
      { label: "Region rule: busy small-amount", value: data.null.region_rule[2], of: 1500, key: true },
      { label: "McCatch: recurring payments", value: data.null.mccatch[1], of: 1500, key: true },
      { label: "Isolation Forest: ordinary cards", value: data.null.iforest[0], of: 1500 },
    ]),
  };
  document.querySelectorAll<HTMLElement>("[data-mini]").forEach((host) => { host.innerHTML = charts[host.dataset.mini!] ?? ""; });
}

const VERDICT: Record<string, string> = {
  "iforest misses more": "Isolation Forest misses more",
  "mccatch misses more": "McCatch misses more",
  tie: "tie, both miss nearly all",
  inconclusive: "inconclusive",
};

// AMENDMENT-2's primary: MG-t miss rate along the share of honest batch payers, at one alert budget.
// McCatch is the filled dot with its cluster interval, Isolation Forest the open ring; the dashed line marks the flip.
export function renderFlip(data: StudyData, budget = "f0.01"): void {
  const host = document.querySelector<HTMLElement>("[data-flip-chart]");
  const controls = document.querySelector<HTMLElement>("[data-flip-budget]");
  const readout = document.querySelector<HTMLElement>("#flip-readout");
  if (!host || !controls || !readout) return;
  const a2 = data.amendment2;
  if (!controls.childElementCount) {
    controls.innerHTML = `<legend>Alert budget, share of the 20,020 cards</legend>` + a2.budgets.map((b) =>
      `<label class="choice choice--inline"><input type="radio" name="flip-budget" value="${b}"><span><b>${budgetLabel(b)}</b></span></label>`).join("");
    controls.addEventListener("change", (e) => renderFlip(data, (e.target as HTMLInputElement).value));
  }
  controls.querySelectorAll<HTMLInputElement>("input").forEach((i) => { i.checked = i.value === budget; });
  host.dataset.budget = budget;

  const cells = a2.flip, n = cells.length;
  const W = Math.max(320, Math.min(1280, Math.round(host.clientWidth) || 960)), narrow = W < 480;
  const H = narrow ? 260 : 300, left = narrow ? 48 : 64, right = narrow ? 56 : 96, top = 32, bottom = 64;
  const colW = (W - left - right) / n, x = (i: number) => left + colW * (i + 0.5);
  const y = (v: number) => top + (H - top - bottom) * (1 - v);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, class: "flipc__svg", focusable: "false" });
  for (const t of [0, 0.5, 1]) {
    svg.appendChild(el("line", { x1: left, x2: W - right + 24, y1: y(t), y2: y(t), class: "flipc__grid" }));
    svg.appendChild(el("text", { x: left - 12, y: y(t) + 5, class: "flipc__tick", "text-anchor": "end" }, t === 0 ? "none" : t === 1 ? "all" : "half"));
  }
  const rule = a2.flip_rule[budget];
  const fi = rule.levels.indexOf(rule.flip_between[1]);
  if (fi > 0) {
    const fx = (x(fi - 1) + x(fi)) / 2;
    svg.appendChild(el("line", { x1: fx, x2: fx, y1: top - 16, y2: H - bottom + 8, class: "flipc__flip" }));
    svg.appendChild(el("text", { x: fx + 8, y: y(0.5) - 8, class: "flipc__note" }, "flip"));
  }
  const off = narrow ? 7 : 10;
  cells.forEach((c, i) => {
    const m = c.rates.mccatch[budget], f = c.rates.iforest[budget];
    svg.appendChild(el("text", { x: x(i), y: H - bottom + 32, class: "flipc__tick", "text-anchor": "middle" }, shareLabel(c.batch)));
    svg.appendChild(el("line", { x1: x(i) + off, x2: x(i) + off, y1: y(m.cluster_boot_95[0]), y2: y(m.cluster_boot_95[1]), class: "flipc__ci" }));
    svg.appendChild(el("circle", { cx: x(i) - off, cy: y(f.rate), r: narrow ? 5 : 7, class: "flipc__if" }));
    svg.appendChild(el("circle", { cx: x(i) + off, cy: y(m.rate), r: narrow ? 5 : 7, class: "flipc__mc" }));
    if (!narrow || i === 0) {
      const low = m.rate < 0.8;
      // a low value sits left of its dot so it never crosses the flip line to its right
      svg.appendChild(el("text", { x: low ? x(i) + off - 14 : x(i) + off + 12, y: low ? y(m.rate) + 6 : y(m.rate) + 28, class: "flipc__val", "text-anchor": low ? "end" : "middle" }, fmtRate(m.rate)));
    }
  });
  svg.appendChild(el("text", { x: W - right + 24, y: H - 4, class: "flipc__axis", "text-anchor": "end" }, "honest batch-payer mixture setting"));
  host.innerHTML = "";
  host.appendChild(svg);

  const first = cells[0].rates, second = cells[1].rates;
  const after = rule.verdicts.slice(1).map((v) => VERDICT[v] ?? v);
  const same = after.every((v) => v === after[0]);
  readout.textContent = `Chosen budget ${budgetLabel(budget)} (${budgetCards(budget, a2.cohort_cards).toLocaleString("en-US")} of ${a2.cohort_cards.toLocaleString("en-US")} cards): McCatch’s miss rate was ${fmtRate(first.mccatch[budget].rate)} with no batch payers and ${fmtRate(second.mccatch[budget].rate)} with a ${shareLabel(cells[1].batch)} batch-payer mixture; Isolation Forest’s was ${fmtRate(first.iforest[budget].rate)} and ${fmtRate(second.iforest[budget].rate)}. Verdict at 0%: ${VERDICT[rule.verdicts[0]] ?? rule.verdicts[0]}; from 1% to 10%: ${same ? after[0] : after.map((text, i) => `${shareLabel(rule.levels[i + 1])}: ${text}`).join("; ")}.`;
  host.setAttribute("aria-label", `Miss rate on planted MG-t cards by honest batch-payer mixture setting at a ${budgetLabel(budget)} budget. ${readout.textContent}`);

  if (!host.dataset.watch) {
    host.dataset.watch = "1";
    let lastW = host.clientWidth;
    new ResizeObserver(() => { if (Math.abs(host.clientWidth - lastW) > 24) { lastW = host.clientWidth; renderFlip(data, host.dataset.budget); } }).observe(host);
  }
}
