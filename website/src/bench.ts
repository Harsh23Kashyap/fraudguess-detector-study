import { caseTitle, DETECTORS, detectorName, fmtCount, fmtRate, type Case, type StudyData } from "./data";
import { downloadJson } from "./export";
import { icon } from "./icons";
import { Playback, reducedMotion } from "./playback";
import { readPrefs, writePrefs } from "./prefs";

const PREFS_KEY = "fraudguess-bench-prefs";
interface Prefs { caseId: string; budget: number; a: string; b: string; }

function esc(s: string): string {
  return s.replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[ch]!);
}

export function mountBench(data: StudyData, app: HTMLElement, evidence: HTMLElement): void {
  const ids = new Set(data.cases.map((c) => c.id));
  const det = new Set(DETECTORS.map((d) => d.id));
  const saved = readPrefs<Prefs>(PREFS_KEY, { caseId: data.cases[0].id, budget: 1000, a: "iforest", b: "mccatch" });
  const prefs: Prefs = {
    caseId: ids.has(saved.caseId) ? saved.caseId : data.cases[0].id,
    budget: saved.budget === 100 ? 100 : 1000,
    a: det.has(saved.a) ? saved.a : "iforest",
    b: det.has(saved.b) ? saved.b : "mccatch",
  };

  const options = DETECTORS.map((d) => `<option value="${d.id}">${esc(d.name)}</option>`).join("");
  app.innerHTML = `
    <div class="bench__controls grid">
      <fieldset class="bench__cases span-6">
        <legend>Planted cell</legend>
        ${data.cases.map((c) => `<label class="choice"><input type="radio" name="case" value="${c.id}"><span><b>${esc(caseTitle(c))}</b><small>${c.replicates} replicates, ${c.planted_cards} planted cards; claims ${c.claim_ids.join(", ")}</small></span></label>`).join("")}
      </fieldset>
      <div class="bench__side span-6 start-7">
        <fieldset class="bench__budget">
          <legend>Alert budget</legend>
          <label class="choice choice--inline"><input type="radio" name="budget" value="100"><span><b>Top 100</b></span></label>
          <label class="choice choice--inline"><input type="radio" name="budget" value="1000"><span><b>Top 1000</b></span></label>
        </fieldset>
        <div class="bench__pick">
          <label for="det-a">Detector A</label><select id="det-a">${options}</select>
          <label for="det-b">Detector B</label><select id="det-b">${options}</select>
        </div>
        <div class="bench__result" id="result" aria-live="polite"></div>
        <div class="btn-row bench__export">
          <button class="btn btn--primary" id="export" type="button">${icon("download", 18)}<span>Download the case record</span></button>
          <p class="bench__note t-small" id="export-note">With the data hash and claim ids; <code>tools/check_export.py</code> recomputes it.</p>
        </div>
      </div>
    </div>`;

  evidence.querySelector(".ev")?.remove();
  evidence.insertAdjacentHTML("beforeend", `
    <div class="ev">
      <div class="ev__controls">
        <button class="btn btn--secondary" id="play" type="button">${icon("play", 18)}<span>Step through replicates</span></button>
        <button class="btn btn--secondary" id="pause" type="button" disabled>${icon("pause", 18)}<span>Pause</span></button>
        <button class="btn btn--secondary" id="reset" type="button">${icon("reset", 18)}<span>Show all</span></button>
      </div>
      <p class="ev__legend t-small" aria-hidden="true"><span id="leg-a"></span><span class="key key--a"></span><span id="leg-b"></span><span class="key key--b"></span><span class="ev__unit">Bar height: the share of a replicate's planted cards each detector missed</span></p>
      <div class="ev__plot" id="ev-plot" role="img" aria-labelledby="ev-h ev-readout"></div>
      <p class="ev__readout" aria-live="polite"><span id="ev-readout"></span> Playback: <span id="playstate">not started</span>.</p>
    </div>`);

  const q = <T extends Element>(s: string, root: ParentNode = app) => root.querySelector<T>(s)!;
  const selA = q<HTMLSelectElement>("#det-a"), selB = q<HTMLSelectElement>("#det-b");
  const result = q<HTMLElement>("#result"), exportBtn = q<HTMLButtonElement>("#export");
  const plot = q<HTMLElement>("#ev-plot", evidence), readout = q<HTMLElement>("#ev-readout", evidence);
  const playBtn = q<HTMLButtonElement>("#play", evidence), pauseBtn = q<HTMLButtonElement>("#pause", evidence);
  const playState = q<HTMLElement>("#playstate", evidence);
  let focusRow = -1;

  const current = (): Case => data.cases.find((c) => c.id === prefs.caseId)!;
  const field = (d: string) => `${d}_miss${prefs.budget}`;

  function sideHtml(label: string, d: string, c: Case): string {
    const s = c.scores[field(d)];
    return `<div class="side"><p class="side__label">${label}: ${esc(detectorName(d))}</p>
      <p class="side__big">${fmtCount(s.misses)} <span>of ${c.planted_cards} missed</span></p>
      <dl class="side__facts"><div><dt>Miss rate</dt><dd>${fmtRate(s.rate)}</dd></div><div><dt>Cluster bootstrap 95%</dt><dd>${fmtRate(s.cluster_boot[0])} to ${fmtRate(s.cluster_boot[1])}</dd></div><div><dt>Wilson 95%, per card</dt><dd>${fmtRate(s.wilson[0])} to ${fmtRate(s.wilson[1])}</dd></div></dl></div>`;
  }

  // One column per replicate: A's misses in ink, B's beside it, as a share of the cards planted in that replicate.
  function drawRows(c: Case): void {
    const a = field(prefs.a), b = field(prefs.b), rows = c.per_replicate, n = rows.length;
    const W = Math.max(320, Math.min(1280, Math.round(plot.clientWidth) || 1280)), H = W < 640 ? 200 : 280, left = 48, bottom = 40, top = 16, plotH = H - top - bottom;
    const colW = (W - left) / n, barW = Math.max(4, Math.min(16, colW / 3));
    const y = (share: number) => top + plotH * (1 - share);
    let svg = `<svg viewBox="0 0 ${W} ${H}" class="ev__svg" focusable="false">`;
    for (const t of [0, 0.5, 1]) svg += `<line class="ev__grid" x1="${left}" x2="${W}" y1="${y(t)}" y2="${y(t)}"/><text class="ev__tick" x="${left - 8}" y="${y(t) + 5}" text-anchor="end">${t === 0 ? "none" : t === 1 ? "all" : "half"}</text>`;
    rows.forEach((r, i) => {
      const cx = left + colW * (i + 0.5), dim = focusRow >= 0 && i !== focusRow ? " is-dim" : "";
      const ha = (plotH * r[a]) / r.planted, hb = (plotH * r[b]) / r.planted;
      svg += `<g class="ev__col${dim}"><rect class="bar--a" x="${cx - barW - 1}" y="${top + plotH - ha}" width="${barW}" height="${Math.max(ha, 2)}" rx="2"/><rect class="bar--b" x="${cx + 1}" y="${top + plotH - hb}" width="${barW}" height="${Math.max(hb, 2)}" rx="2"/>`;
      if (n <= 15 || i % 5 === 4 || i === 0) svg += `<text class="ev__tick" x="${cx}" y="${H - 12}" text-anchor="${i === n - 1 ? "end" : "middle"}">${r.cell_rep + 1}</text>`;
      svg += `</g>`;
    });
    plot.innerHTML = svg + `</svg>`;
    if (focusRow >= 0) {
      const r = rows[focusRow];
      readout.textContent = `Replicate ${r.cell_rep + 1} of ${n}: A missed ${fmtCount(r[a])} and B missed ${fmtCount(r[b])} of its ${r.planted} planted cards.`;
    } else {
      readout.textContent = `All ${n} replicates: A missed ${fmtCount(c.scores[a].misses)} and B missed ${fmtCount(c.scores[b].misses)} of ${c.planted_cards} planted cards.`;
    }
  }

  function update(): void {
    const c = current();
    app.querySelectorAll<HTMLInputElement>('input[name="case"]').forEach((i) => { i.checked = i.value === c.id; });
    app.querySelectorAll<HTMLInputElement>('input[name="budget"]').forEach((i) => { i.checked = Number(i.value) === prefs.budget; });
    selA.value = prefs.a; selB.value = prefs.b;
    q<HTMLElement>("#leg-a", evidence).textContent = `A: ${detectorName(prefs.a)}`;
    q<HTMLElement>("#leg-b", evidence).textContent = `B: ${detectorName(prefs.b)}`;
    if (prefs.a === prefs.b) {
      result.innerHTML = `<p class="bench__empty">Pick two different detectors to compare them.</p>`;
      exportBtn.disabled = true;
    } else {
      const sa = c.scores[field(prefs.a)], sb = c.scores[field(prefs.b)];
      result.innerHTML = `<div class="sides">${sideHtml("A", prefs.a, c)}${sideHtml("B", prefs.b, c)}</div>
        <p class="bench__diff">Miss-rate difference, A minus B: <b>${(sa.rate - sb.rate).toFixed(3)}</b> at the top-${prefs.budget} budget.</p>`;
      exportBtn.disabled = false;
    }
    drawRows(c);
    writePrefs(PREFS_KEY, prefs);
  }

  let player: Playback;
  function newPlayer(): void {
    player?.dispose();
    player = new Playback(current().per_replicate.length, 450, (i) => {
      focusRow = i;
      drawRows(current());
    }, (s) => {
      playState.textContent = s;
      playBtn.disabled = s === "playing";
      pauseBtn.disabled = s !== "playing";
    });
  }

  app.addEventListener("change", (e) => {
    const t = e.target as HTMLInputElement | HTMLSelectElement;
    if (t.name === "case") { prefs.caseId = t.value; focusRow = -1; newPlayer(); }
    else if (t.name === "budget") prefs.budget = Number(t.value);
    else if (t.id === "det-a") prefs.a = t.value;
    else if (t.id === "det-b") prefs.b = t.value;
    update();
  });
  playBtn.addEventListener("click", () => { if (reducedMotion.matches) { focusRow = -1; drawRows(current()); playState.textContent = "done"; return; } if (focusRow < 0 || focusRow >= current().per_replicate.length - 1) player.reset(); player.play(); });
  pauseBtn.addEventListener("click", () => player.pause());
  q<HTMLButtonElement>("#reset", evidence).addEventListener("click", () => { player.pause(); focusRow = -1; drawRows(current()); });
  if (reducedMotion.matches) playBtn.hidden = pauseBtn.hidden = true;

  exportBtn.addEventListener("click", () => {
    const c = current();
    const pick = (d: string) => ({ detector: d, ...c.scores[field(d)] });
    downloadJson(`fraudguess-case-${c.id}-top${prefs.budget}.json`, {
      case_id: c.id, budget: prefs.budget, case: { kind: c.kind, size: c.size, group: c.group, jitter: c.jitter, replicates: c.replicates, planted_cards: c.planted_cards },
      a: pick(prefs.a), b: pick(prefs.b), difference: c.scores[field(prefs.a)].rate - c.scores[field(prefs.b)].rate,
      per_replicate: c.per_replicate.map((r) => ({ replicate: r.replicate, planted: r.planted, a: r[field(prefs.a)], b: r[field(prefs.b)] })),
    }, data, c.claim_ids);
  });

  let lastW = plot.clientWidth;
  new ResizeObserver(() => { if (Math.abs(plot.clientWidth - lastW) > 24) { lastW = plot.clientWidth; drawRows(current()); } }).observe(plot);

  newPlayer();
  update();
}
