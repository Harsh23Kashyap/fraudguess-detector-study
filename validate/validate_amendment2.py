"""Second implementation for AMENDMENT-2 (written apart from the producer; imports no package module).

Usage: python3 validate/validate_amendment2.py <run> <out.json> [--no-corruptions]

Works only from raw outputs and the registered text:
- results/amendment2/<run>/{plan.json, progress.jsonl, analysis.json, scores/*.npz, receipts/*.json.gz}
- results/freeze-amendment2.json (seal), results/amendment2-run.json (output hashes, for a2run1)
- results/extension/eval1/{progress.jsonl, receipts} (re-scoring identities)
The cohort, budgets, verdict rule and flip rule are rebuilt from AMENDMENT-2.md and PROTOCOL.md:
miss rate = planted cards outside the top k / planted cards (the paper's top-k alert reading);
paired difference Isolation Forest minus McCatch on the same replicates; tie if the 95% cluster
interval lies inside (-0.10, 0.10); else at least 10 differing replicate-seed pairs and the interval
above 0.10 (iforest misses more) or below -0.10 (mccatch misses more); else inconclusive.
Point values, tie bounds, Wilson intervals, pair counts and verdicts must match exactly; the cluster
interval is recomputed with an independent resampling stream and must agree within BOOT_TOL.
"""
import copy
import gzip
import hashlib
import io
import json
import math
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N_CARDS, PLANTED = 20_020, 20
FRACTIONS = (0.001, 0.0025, 0.005, 0.01, 0.02, 0.05)
BUDGET_LABELS = [f"f{f:g}" for f in FRACTIONS] + ["k100", "k1000"]
MARGIN, FLOOR = 0.10, 10
BOOT, BOOT_SEED, BOOT_TOL = 10_000, 424_242, 0.02
TIE_DRAWS = 20
Z = 1.959963984540054
SWEEP_SPEC = (
    [("batch", "MG-t", 0, 0.10, 0.05, b) for b in (0.0, 0.01, 0.02, 0.05, 0.10)]
    + [("recurring", "MG-$", 0, r, 0.05, 0.0) for r in (0.0, 0.05, 0.10, 0.20)]
    + [("small", "Small-$", 0, 0.10, s, 0.0) for s in (0.0, 0.025, 0.05, 0.10)]
    + [("jitter", "MG-t", j, 0.10, 0.05, b) for b in (0.0, 0.05) for j in (1, 2, 5, 10)]
)
RESCORE_SPEC = {"primary": ("MG-t", 0, 30), "mg_dollar": ("MG-$", 0, 15), "small_dollar": ("Small-$", 0, 15),
                "mgt_j10": ("MG-t", 10, 15), "mgt_j10_seeds_j0": ("MG-t", 0, 15)}
AXES = {"mgt_lookalike_share": ("batch", "MG-t", "batch"), "mgdollar_recurring_share": ("recurring", "MG-$", "recurring"),
        "smalldollar_small_share": ("small", "Small-$", "small")}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load(run):
    d = os.path.join(PKG, "results/amendment2", run)
    recs = [json.loads(line) for line in open(os.path.join(d, "progress.jsonl")) if line.strip()]
    npz = {}
    for r in recs:
        with np.load(os.path.join(d, "scores", f"mccatch-a{r['a2']:04d}.npz")) as z:
            npz[r["a2"]] = {"scores": z["scores"].copy(), "planted": z["planted"].copy()}
    receipts = {}
    for r in recs:
        p = os.path.join(d, "receipts", f"mccatch-a{r['a2']:04d}.json.gz")
        receipts[r["a2"]] = json.loads(gzip.open(p).read()) if os.path.exists(p) else None
    return {"dir": d, "recs": recs, "npz": npz, "receipts": receipts,
            "analysis": json.load(open(os.path.join(d, "analysis.json"))),
            "plan": json.load(open(os.path.join(d, "plan.json")))}


# Exact tie bounds from a score vector or from rank counts.
def bounds_from_ranks(greater, geq, k):
    """Fewest and most misses over every tie-break, given for each planted card the number of cards scored
    strictly higher (greater) and at least as high (geq, itself included)."""
    groups = {}
    for g, q in zip(greater, geq):
        groups[(g, q)] = groups.get((g, q), 0) + 1
    caught_max = caught_min = 0
    for (g, q), p in groups.items():
        slots = max(0, min(q, k) - g)
        caught_max += min(p, slots)
        caught_min += max(0, slots - ((q - g) - p))
    n = len(greater)
    return n - caught_max, n - caught_min


def ranks_from_scores(s, planted):
    srt = np.sort(s)
    v = s[planted]
    greater = len(s) - np.searchsorted(srt, v, side="right")
    geq = len(s) - np.searchsorted(srt, v, side="left")
    return greater.astype(int).tolist(), geq.astype(int).tolist()


# Statistics.
def wilson(x, n):
    if n == 0:
        return [0.0, 1.0]
    p = x / n
    den = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / den
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / den
    return [max(0.0, c - h), min(1.0, c + h)]


def per_rep_miss(r, det, b, field="draw_mean"):
    return float(np.mean(r[f"{det}_budget"][b][field]))


def boot_idx(n, rng):
    return rng.integers(0, n, size=(BOOT, n))


def _ci(x):
    """95% percentile interval plus the band of percentiles 1.5-3.5 and 96.5-98.5 of the same resamples, so a
    stored endpoint from another resampling stream can be judged against Monte Carlo spread on a discrete
    distribution (15 replicates with all-or-none misses put atoms 1/15 apart)."""
    p = np.percentile(x, [1.5, 2.5, 3.5, 96.5, 97.5, 98.5])
    return [float(p[1]), float(p[4])], [(float(p[0]), float(p[2])), (float(p[3]), float(p[5]))]


def boot_ratio(m, pl, idx):
    m, pl = np.asarray(m, float), np.asarray(pl, float)
    return _ci(m[idx].sum(1) / pl[idx].sum(1))


def boot_paired(a, b, pl, idx):
    a, b, pl = (np.asarray(v, float) for v in (a, b, pl))
    return _ci((a[idx].sum(1) - b[idx].sum(1)) / pl[idx].sum(1))


def ci_agrees(mine, band, stored):
    """Within BOOT_TOL of the recomputed endpoint, or inside its 1.5-3.5 (97.5: 96.5-98.5) percentile band."""
    gap = max(abs(mine[0] - stored[0]), abs(mine[1] - stored[1]))
    inside = band[0][0] - 1e-12 <= stored[0] <= band[0][1] + 1e-12 and band[1][0] - 1e-12 <= stored[1] <= band[1][1] + 1e-12
    return gap <= BOOT_TOL or inside, gap


def verdict(ci, pairs):
    if -MARGIN < ci[0] and ci[1] < MARGIN:
        return "tie"
    if pairs < FLOOR:
        return "inconclusive"
    if ci[0] > MARGIN:
        return "iforest misses more"
    if ci[1] < -MARGIN:
        return "mccatch misses more"
    return "inconclusive"


def flip(levels, verdicts):
    for i in range(len(verdicts) - 1):
        if verdicts[i] != verdicts[i + 1]:
            return [levels[i], levels[i + 1]], verdicts[i], verdicts[i + 1]
    return None, verdicts[0], verdicts[-1]  # no flip: reported as from = to = the common verdict


class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=""):
        self.items.append({"name": name, "ok": bool(ok), "detail": str(detail)[:600]})
        return bool(ok)

    @property
    def ok(self):
        return all(c["ok"] for c in self.items)


def close(x, y, tol=1e-9):
    if isinstance(x, (list, tuple)) and isinstance(y, (list, tuple)):
        return len(x) == len(y) and all(close(a, b, tol) for a, b in zip(x, y))
    if x is None or y is None:
        return x is y
    return abs(float(x) - float(y)) <= tol


def cell_key(r):
    return (r["axis"], r["kind"], r["jitter"], r["recurring"], r["small"], r["batch"])


# Checks.
def validate(D, run, seal_files=None, run_hashes=None, eval1=None, boot=True):
    C = Checks()
    recs, A = D["recs"], D["analysis"]
    by = {r["a2"]: r for r in recs}

    # seal and input hashes
    if seal_files is not None:
        bad = [f for f, h in seal_files.items() if h != h_of(f)]
        C.add("seal: every file in freeze-amendment2.json has its sealed sha256", not bad, bad or f"{len(seal_files)} files")
    if run_hashes is not None:
        bad = [f for f, h in run_hashes.items() if os.path.exists(os.path.join(PKG, f)) and sha(os.path.join(PKG, f)) != h]
        C.add("input hashes equal the run record (amendment2-run.json)", not bad, bad or f"{len(run_hashes)} files")

    # cohort and splits
    ids = [r["a2"] for r in recs]
    C.add("cohort: 405 replicates, a2 ids 0..404 each once", sorted(ids) == list(range(405)) and len(ids) == 405,
          f"{len(ids)} records, {len(set(ids))} distinct")
    sweep = [r for r in recs if r["block"] == "sweep"]
    cells = {}
    for r in sweep:
        cells.setdefault(cell_key(r), []).append(r)
    spec = {tuple(s) for s in SWEEP_SPEC}
    reps_ok = all(sorted(x["cell_rep"] for x in v) == list(range(15)) for v in cells.values())
    C.add("cohort: 21 sweep cells exactly as AMENDMENT-2, 15 replicates each with cell_rep 0..14",
          set(cells) == spec and reps_ok and len(sweep) == 315, f"{len(cells)} cells, {len(sweep)} sweep records")
    resc = [r for r in recs if r["block"] == "rescore"]
    rc = {}
    for r in resc:
        rc.setdefault(r["cell"], []).append(r)
    ok = set(rc) == set(RESCORE_SPEC) and all(
        len(rc[c]) == n and all(r["kind"] == k and r["jitter"] == j and r["size"] == 40 and r["group"] == 20 for r in rc[c])
        for c, (k, j, n) in RESCORE_SPEC.items())
    j10 = sorted(r["eval1_replicate"] for r in rc.get("mgt_j10", []))
    j0 = sorted(r["eval1_replicate"] for r in rc.get("mgt_j10_seeds_j0", []))
    C.add("cohort: 90 re-scored eval1 replicates (30, 15, 15, 15, 15); the jitter pair uses the same eval1 replicates",
          ok and j10 == j0 and len(j10) == 15, f"{ {c: len(v) for c, v in rc.items()} }")
    ev = [r["eval1_replicate"] for r in resc]
    C.add("cohort: no eval1 replicate appears twice inside one re-scored cell",
          all(len({r["eval1_replicate"] for r in v}) == len(v) for v in rc.values()), f"{len(ev)} rows")

    # per-record identities
    bad = []
    for r in recs:
        hk = r["honest_kind_counts"]
        exp_b = {f"f{f:g}": max(1, int(round(f * r["n_cards"]))) for f in FRACTIONS}
        exp_b.update({"k100": 100, "k1000": 1000})
        if r["n_cards"] != N_CARDS or r["planted"] != PLANTED or sum(hk) + r["planted"] != r["n_cards"] \
                or r["budgets"] != exp_b or (r["block"] == "sweep" and r["batch"] == 0 and hk[3] != 0) \
                or (r["block"] == "sweep" and r["batch"] > 0 and hk[3] == 0) \
                or (r["block"] == "rescore" and hk[3] != 0):
            bad.append(r["a2"])
    C.add("identities: 20,020 cards, 20 planted, honest kinds + planted = cards, budgets = round(f x cards), batch kind present iff its share > 0",
          not bad, bad[:10] or f"{len(recs)} records")
    # paired backgrounds: same mix and same cell_rep -> same honest kind counts and transaction count
    base = {}
    for r in sweep:
        if r["jitter"] == 0:
            base[(r["recurring"], r["small"], r["batch"], r["cell_rep"])] = r
    bad = []
    n_pair = 0
    for r in sweep:
        b = base.get((r["recurring"], r["small"], r["batch"], r["cell_rep"]))
        if b is not None and b is not r:
            n_pair += 1
            if b["honest_kind_counts"] != r["honest_kind_counts"] or b["n_tx"] != r["n_tx"]:
                bad.append(r["a2"])
    C.add("pairing: replicates with the same mix and index share the background (honest kind counts and transaction count equal)",
          not bad and n_pair >= 120, f"{n_pair} pairs checked, mismatches {bad[:10]}")

    # McCatch from stored score vectors
    bad_hash, bad_rank, bad_bound, bad_draw, bad_top, bad_rec = [], [], [], [], [], []
    for r in recs:
        a = r["a2"]
        z, rec = D["npz"][a], D["receipts"][a]
        s, pl = z["scores"], z["planted"]
        h = hashlib.sha256(np.ascontiguousarray(s).tobytes()).hexdigest()
        if rec is None or rec.get("status") != "ok" or rec.get("n_points") != len(s) or rec.get("scores_sha256") != h:
            bad_rec.append(a) if rec is None or rec.get("status") != "ok" else bad_hash.append(a)
        if len(pl) != r["planted"] or len(s) != r["n_cards"]:
            bad_rank.append(a)
            continue
        g, q = ranks_from_scores(s, pl)
        if g != r["mccatch_planted_greater"] or q != r["mccatch_planted_geq"] \
                or len(np.unique(s)) != r["mccatch_n_distinct_scores"]:
            bad_rank.append(a)
        order = np.argsort(-s, kind="stable")
        is_p = np.zeros(len(s), bool)
        is_p[pl] = True
        for lab, k in r["budgets"].items():
            lo, hi = bounds_from_ranks(g, q, k)
            e = r["mccatch_budget"][lab]
            if e["lo"] != [lo] or e["hi"] != [hi]:
                bad_bound.append((a, lab))
            d = e.get("draws", [])
            if len(d) != TIE_DRAWS or min(d) < lo or max(d) > hi or not close(np.mean(d), e["draw_mean"][0]):
                bad_draw.append((a, lab))
            if lab in r["mccatch_top_honest_kinds"]:
                if sum(r["mccatch_top_honest_kinds"][lab]) != k - int(is_p[order[:k]].sum()):
                    bad_top.append((a, lab))
    C.add("mccatch: one ok receipt per replicate", not bad_rec, bad_rec[:10] or f"{len(recs)} receipts")
    C.add("mccatch: sha256 of every stored score vector equals its receipt", not bad_hash, bad_hash[:10] or f"{len(recs)} vectors")
    C.add("mccatch: planted ranks (strictly greater, at least as high) and distinct-score counts recomputed from scores",
          not bad_rank, bad_rank[:10])
    C.add("mccatch: exact fewest and most misses at all 8 budgets recomputed from scores", not bad_bound,
          bad_bound[:10] or f"{len(recs) * 8} cells")
    C.add("mccatch: 20 tie-break draws per budget lie inside the exact bounds and average to draw_mean", not bad_draw,
          bad_draw[:10])
    C.add("mccatch: honest cards in the stable top k = k minus planted cards there", not bad_top, bad_top[:10])

    # other scorers: seed-0 bounds from stored ranks; every seed's draw mean inside its own bounds
    bad, bad_in = [], []
    n_checked = 0
    for r in recs:
        for det in [k[:-7] for k in r if k.endswith("_budget") and k != "mccatch_budget"]:
            g, q = r[f"{det}_planted_greater"], r[f"{det}_planted_geq"]
            if len(g) != r["planted"] or any(x > y for x, y in zip(g, q)):
                bad.append((r["a2"], det, "ranks"))
                continue
            for lab, k in r["budgets"].items():
                e = r[f"{det}_budget"][lab]
                lo, hi = bounds_from_ranks(g, q, k)
                n_checked += 1
                if e["lo"][0] != lo or e["hi"][0] != hi:
                    bad.append((r["a2"], det, lab))
                if any(not (l - 1e-9 <= m <= h + 1e-9) for l, m, h in zip(e["lo"], e["draw_mean"], e["hi"])):
                    bad_in.append((r["a2"], det, lab))
                if "draws" in e and (len(e["draws"]) != TIE_DRAWS or not close(np.mean(e["draws"]), e["draw_mean"][0])):
                    bad_in.append((r["a2"], det, lab, "draws"))
    C.add("other scorers: seed-0 exact tie bounds recomputed from stored planted ranks", not bad, bad[:10] or f"{n_checked} cells")
    C.add("other scorers: every seed's tie-draw mean lies inside its bounds; stored draws average to it", not bad_in, bad_in[:10])

    # re-scoring identities against eval1
    if eval1 is not None:
        e1, e1hash = eval1
        n_f = n_eq = n_h = n_heq = 0
        bad = []
        for r in resc:
            if not r["same_as_eval1"]:
                continue
            o = e1[r["eval1_replicate"]]
            if o["kind"] != r["kind"] or o["jitter"] != r["jitter"] or o["size"] != r["size"] or o["group"] != r["group"]:
                bad.append((r["a2"], "cell"))
            for key in [k for k in r if k.startswith("sealed_")]:
                n_f += 1
                if o.get(key[len("sealed_"):]) == r[key]:
                    n_eq += 1
                else:
                    bad.append((r["a2"], key))
            n_h += 1
            if e1hash.get(r["eval1_replicate"]) == D["receipts"][r["a2"]]["scores_sha256"]:
                n_heq += 1
            else:
                bad.append((r["a2"], "hash"))
        C.add("re-scoring: sealed miss fields and McCatch score hashes equal eval1",
              not bad and n_h == 75 and n_f == 870, f"{n_eq} of {n_f} fields, {n_heq} of {n_h} hashes, bad {bad[:6]}")
        rcA = A["rescore_checks"]
        C.add("re-scoring: analysis.json rescore_checks equal the recount",
              rcA == {"replicates": n_h, "mccatch_hash_equal": n_heq, "sealed_miss_fields": n_f, "sealed_miss_fields_equal": n_eq},
              rcA)

    # cell rates and contrasts, recomputed
    rng = np.random.default_rng(BOOT_SEED)
    rec_cells = {}
    bad_rate, bad_ci, bad_con, bad_v = [], [], [], []
    max_ci_gap = 0.0

    def check_group(name, rows, entry):
        nonlocal max_ci_gap
        rows = sorted(rows, key=lambda x: x["a2"])
        pl = [x["planted"] for x in rows]
        P = sum(pl)
        idx = boot_idx(len(rows), rng) if boot else None
        if entry["replicates"] != len(rows) or entry["planted_cards"] != P:
            bad_rate.append((name, "counts"))
        ds = [x["mccatch_n_distinct_scores"] for x in rows]
        if not close(entry["mccatch_distinct_scores"], [min(ds), float(np.median(ds)), max(ds)]):
            bad_rate.append((name, "distinct"))
        if not close(entry["mccatch_best_rank_median"], float(np.median([min(x["mccatch_planted_greater"]) for x in rows]))):
            bad_rate.append((name, "best_rank"))
        out = {}
        for det, per in entry["rates"].items():
            for b, e in per.items():
                m = [per_rep_miss(x, det, b) for x in rows]
                lo = sum(per_rep_miss(x, det, b, "lo") for x in rows)
                hi = sum(per_rep_miss(x, det, b, "hi") for x in rows)
                M = sum(m)
                if not (close(e["misses"], M) and close(e["rate"], M / P) and close(e["tie_bounds"], [lo / P, hi / P])
                        and close(e["wilson"], wilson(round(M), P))):
                    bad_rate.append((name, det, b))
                if boot:
                    ci, band = boot_ratio(m, pl, idx)
                    agree, gap = ci_agrees(ci, band, e["cluster_boot_95"])
                    max_ci_gap = max(max_ci_gap, gap)
                    if not agree:
                        bad_ci.append((name, det, b, round(gap, 4)))
                out[(det, b)] = M / P
        for b, e in entry.get("contrast_iforest_minus_mccatch", {}).items():
            fi = [per_rep_miss(x, "iforest", b) for x in rows]
            fm = [per_rep_miss(x, "mccatch", b) for x in rows]
            pairs = sum(1 for x in rows for v in x["iforest_budget"][b]["draw_mean"]
                        if v != x["mccatch_budget"][b]["draw_mean"][0])
            if not (close(e["difference"], (sum(fi) - sum(fm)) / P) and e["replicate_seed_pairs_differing"] == pairs):
                bad_con.append((name, b))
            if verdict(e["cluster_boot_95"], pairs) != e["verdict"]:
                bad_v.append((name, b, "rule on stored interval"))
            if boot:
                ci, band = boot_paired(fi, fm, pl, idx)
                agree, gap = ci_agrees(ci, band, e["cluster_boot_95"])
                max_ci_gap = max(max_ci_gap, gap)
                if not agree:
                    bad_ci.append((name, "contrast", b, round(gap, 4)))
                if verdict(ci, pairs) != e["verdict"]:
                    bad_v.append((name, b, "rule on recomputed interval", ci))
            out[("verdict", b)] = e["verdict"]
            out[("diff", b)] = (sum(fi) - sum(fm)) / P
        return out

    A_cells = {(c["axis"], c["kind"], c["jitter"], c["recurring"], c["small"], c["batch"]): c for c in A["sweep_cells"]}
    C.add("analysis: 21 sweep cells, the same cells as the cohort", set(A_cells) == set(cells), f"{len(A_cells)}")
    for key, rows in cells.items():
        if key in A_cells:
            rec_cells[key] = check_group(str(key), rows, A_cells[key])
    for c, rows in rc.items():
        if c in A["rescore"]:
            rec_cells[c] = check_group(c, rows, A["rescore"][c])
        else:
            bad_rate.append((c, "missing in analysis"))
    C.add("rates: misses, rate, tie bounds and Wilson interval recomputed for every cell, scorer and budget (exact)",
          not bad_rate, bad_rate[:10])
    C.add("contrasts: paired difference and differing replicate-seed pairs recomputed (exact)", not bad_con, bad_con[:10])
    C.add("verdicts: the registered rule reproduces every verdict, on the stored and on the recomputed interval",
          not bad_v, bad_v[:6])
    if boot:
        C.add(f"cluster intervals: independent 10,000-resample recomputation within {BOOT_TOL} or inside the recomputed 1.5-3.5 / 96.5-98.5 percentile band",
              not bad_ci,
              f"max gap {max_ci_gap:.4f}; {bad_ci[:6]}")

    # flip rules and the primary endpoint
    bad = []
    for name, (axis, kind, field) in AXES.items():
        rows = sorted([k for k in cells if k[0] == axis and k[1] == kind], key=lambda k: k[{"batch": 5, "recurring": 3, "small": 4}[field]])
        levels = [k[{"batch": 5, "recurring": 3, "small": 4}[field]] for k in rows]
        for b in BUDGET_LABELS:
            vs = [rec_cells[k][("verdict", b)] for k in rows]
            fb, fr, to = flip(levels, vs)
            e = A["flip_rules"][name][b]
            if e["levels"] != levels or e["verdicts"] != vs or e.get("flip_between") != fb or e.get("from") != fr or e.get("to") != to:
                bad.append((name, b))
    C.add("flip rules: levels, verdicts and first flip recomputed for 3 axes x 8 budgets", not bad, bad[:10])
    rows = sorted([k for k in cells if k[0] == "batch"], key=lambda k: k[5])
    levels = [k[5] for k in rows]
    vs = [rec_cells[k][("verdict", "f0.01")] for k in rows]
    fb, fr, to = flip(levels, vs)
    P = A["primary"]
    C.add("PRIMARY: MG-t flip-point rule at the 1% budget (200 of 20,020) along batch share recomputed",
          P["levels"] == levels and P["verdicts"] == vs and P["flip_between"] == fb and P["from"] == fr and P["to"] == to
          and A["primary_budget"] == "f0.01", f"verdicts {vs}, flip {fb}")
    primary = {"levels": levels, "verdicts": vs, "flip_between": fb, "from": fr, "to": to,
               "difference_by_share": [rec_cells[k][("diff", "f0.01")] for k in rows],
               "mccatch_rate_by_share": [rec_cells[k][("mccatch", "f0.01")] for k in rows],
               "iforest_rate_by_share": [rec_cells[k][("iforest", "f0.01")] for k in rows]}

    # paired jitter contrasts
    bad = []
    for key, e in A["jitter"].items():
        b_share, j = float(key.split("_j")[0][5:]), int(key.split("_j")[1])
        cj = cells.get(("jitter", "MG-t", j, 0.10, 0.05, b_share))
        c0 = cells.get(("batch", "MG-t", 0, 0.10, 0.05, b_share))
        if not cj or not c0:
            bad.append((key, "cells"))
            continue
        cj = sorted(cj, key=lambda x: x["cell_rep"])
        c0 = sorted(c0, key=lambda x: x["cell_rep"])
        pl = [x["planted"] for x in cj]
        for det, per in e.items():
            for b, v in per.items():
                d = (sum(per_rep_miss(x, det, b) for x in cj) - sum(per_rep_miss(x, det, b) for x in c0)) / sum(pl)
                if not close(v["difference"], d):
                    bad.append((key, det, b))
    rj = sorted(rc["mgt_j10"], key=lambda x: x["eval1_replicate"])
    r0 = sorted(rc["mgt_j10_seeds_j0"], key=lambda x: x["eval1_replicate"])
    for det, per in A["rescore_jitter_paired"].items():
        for b, v in per.items():
            d = (sum(per_rep_miss(x, det, b) for x in rj) - sum(per_rep_miss(x, det, b) for x in r0)) / sum(x["planted"] for x in rj)
            if not close(v["j10_minus_j0"], d):
                bad.append(("rescore_j10", det, b))
    C.add("jitter: paired j minus 0 differences on the same backgrounds and on the same eval1 replicates recomputed (exact)",
          not bad, bad[:10] or f"{len(A['jitter'])} sweep contrasts + re-scored pair")
    return C, primary


_H = {}


def h_of(rel):
    if rel not in _H:
        _H[rel] = sha(os.path.join(PKG, rel))
    return _H[rel]


# Planted corruptions.
def corruptions(D, eval1, boot):
    def first(D2, pred):
        return next(r for r in D2["recs"] if pred(r))

    def c_reorder(D2):  # reorder: swap two McCatch scores (a planted card and a top-ranked honest card)
        r = first(D2, lambda r: r["block"] == "sweep" and r["batch"] == 0 and r["kind"] == "MG-t" and r["jitter"] == 0)
        z = D2["npz"][r["a2"]]
        s = z["scores"]
        p = int(z["planted"][int(np.argmax(r["mccatch_planted_greater"]))])
        top = int(np.argmax(np.where(np.isin(np.arange(len(s)), z["planted"]), -np.inf, s)))
        s[p], s[top] = s[top], s[p]

    def c_reorder_rows(D2):  # reorder: swap the cell_rep of two replicates in different cells
        a = first(D2, lambda r: r["block"] == "sweep" and r["axis"] == "batch" and r["batch"] == 0.0)
        b = first(D2, lambda r: r["block"] == "sweep" and r["axis"] == "batch" and r["batch"] == 0.01 and r["cell_rep"] != a["cell_rep"])
        a["cell_rep"], b["cell_rep"] = b["cell_rep"], a["cell_rep"]

    def c_score(D2):  # score change: raise one planted card's McCatch score
        r = first(D2, lambda r: r["block"] == "sweep" and r["batch"] == 0.01 and r["kind"] == "MG-t")
        z = D2["npz"][r["a2"]]
        z["scores"][z["planted"][0]] += 1.0

    def c_drawmean(D2):  # score change in the record: one tie-draw mean
        r = first(D2, lambda r: r["block"] == "sweep" and r["batch"] == 0.0 and r["kind"] == "MG-t")
        r["mccatch_budget"]["f0.01"]["draw_mean"][0] = max(0.0, r["mccatch_budget"]["f0.01"]["draw_mean"][0] - 3)

    def c_iforest_miss(D2):  # score change for Isolation Forest seed 2 (stored bounds and draw mean)
        r = first(D2, lambda r: r["block"] == "sweep" and r["batch"] == 0.0 and r["kind"] == "MG-t")
        e = r["iforest_budget"]["f0.01"]
        e["lo"][2] = e["hi"][2] = 0
        e["draw_mean"][2] = 0.0

    def c_membership(D2):  # membership change: move a replicate to another look-alike share
        r = first(D2, lambda r: r["block"] == "sweep" and r["axis"] == "batch" and r["batch"] == 0.05)
        r["batch"] = 0.10

    def c_drop(D2):  # membership change: drop one replicate
        D2["recs"] = [r for r in D2["recs"] if r["a2"] != 200]

    def c_duplicate(D2):  # membership change: a replicate counted twice
        D2["recs"].append(copy.deepcopy(D2["recs"][-1]))

    def c_label(D2):  # label flip: a planted card becomes honest and an honest card planted
        r = first(D2, lambda r: r["block"] == "sweep" and r["batch"] == 0.02 and r["kind"] == "MG-t")
        z = D2["npz"][r["a2"]]
        honest = int(np.setdiff1d(np.arange(len(z["scores"])), z["planted"])[0])
        z["planted"] = np.sort(np.append(z["planted"][1:], honest))

    def c_verdict(D2):  # label flip in the analysis: a verdict
        D2["analysis"]["sweep_cells"][1]["contrast_iforest_minus_mccatch"]["f0.01"]["verdict"] = "iforest misses more"

    def c_flip(D2):  # primary endpoint corrupted
        D2["analysis"]["primary"]["flip_between"] = [0.01, 0.02]

    def c_receipt(D2):  # hash: a receipt that does not belong to its score vector
        a = D2["recs"][5]["a2"]
        D2["receipts"][a] = dict(D2["receipts"][a], scores_sha256="0" * 64)

    def c_seal(D2):  # hash: the sealed amendment text edited after the seal
        _H["AMENDMENT-2.md"] = hashlib.sha256(open(os.path.join(PKG, "AMENDMENT-2.md"), "rb").read() + b"\n").hexdigest()

    def c_kind_counts(D2):  # identity: honest kind counts that no longer add up
        D2["recs"][7]["honest_kind_counts"][0] += 1

    def c_ci(D2):  # a reported interval narrowed
        D2["analysis"]["sweep_cells"][0]["contrast_iforest_minus_mccatch"]["f0.01"]["cluster_boot_95"][0] += 0.05

    def c_rescore(D2):  # a sealed eval1 field changed in the re-scoring
        r = first(D2, lambda r: r["block"] == "rescore" and r["cell"] == "primary")
        r["sealed_mccatch_miss1000_per_seed"][0] += 1

    tests = [("reorder: swap a planted and an honest McCatch score", c_reorder),
             ("reorder: swap the cell_rep of two replicates across cells", c_reorder_rows),
             ("score change: one planted McCatch score raised", c_score),
             ("score change: one McCatch tie-draw mean lowered by 3", c_drawmean),
             ("score change: one Isolation Forest seed's misses set to 0", c_iforest_miss),
             ("membership change: replicate moved from 5% to 10% look-alike share", c_membership),
             ("membership change: one replicate dropped", c_drop),
             ("membership change: one replicate duplicated", c_duplicate),
             ("label flip: one planted card swapped for an honest card", c_label),
             ("label flip: a verdict in analysis.json changed", c_verdict),
             ("primary endpoint: flip point moved", c_flip),
             ("hash: receipt hash replaced", c_receipt),
             ("hash: AMENDMENT-2.md edited after the seal", c_seal),
             ("identity: honest kind counts off by one", c_kind_counts),
             ("interval: a reported cluster interval narrowed by 0.05 (bootstrap on)", c_ci),
             ("re-scoring: a sealed eval1 miss field changed", c_rescore)]
    out = []
    seal = json.load(open(os.path.join(PKG, "results/freeze-amendment2.json")))["files"]
    for name, fn in tests:
        D2 = copy.deepcopy(D)
        saved = dict(_H)
        fn(D2)
        try:
            C, _ = validate(D2, None, seal_files=seal, eval1=eval1, boot=boot or "bootstrap on" in name)
            failed = [c["name"] for c in C.items if not c["ok"]]
            rejected = bool(failed)
            why = failed[:3]
        except Exception as exc:  # a crash on corrupted input is a rejection, recorded as such
            rejected, why = True, [f"exception {type(exc).__name__}: {exc}"[:200]]
        _H.clear()
        _H.update(saved)
        out.append({"name": name, "rejected": rejected, "failed_checks": why})
    return out


def load_eval1():
    d = os.path.join(PKG, "results/extension/eval1")
    e1 = {}
    for line in open(os.path.join(d, "progress.jsonl")):
        if line.strip():
            r = json.loads(line)
            e1[r["replicate"]] = r
    hashes = {}
    for rid in e1:
        p = os.path.join(d, "receipts", f"mccatch-r{rid:04d}.json.gz")
        if os.path.exists(p):
            hashes[rid] = json.loads(gzip.open(p).read()).get("scores_sha256")
    return e1, hashes


def main():
    run, out = sys.argv[1], sys.argv[2]
    do_corrupt = "--no-corruptions" not in sys.argv
    D = load(run)
    seal = json.load(open(os.path.join(PKG, "results/freeze-amendment2.json")))
    run_rec = json.load(open(os.path.join(PKG, "results/amendment2-run.json")))
    run_hashes = run_rec["sha256"] if run == run_rec.get("outputs", [""])[0].split("/")[2] else None
    eval1 = load_eval1()
    C, primary = validate(D, run, seal_files=seal["files"], run_hashes=run_hashes, eval1=eval1)
    started = D["plan"].get("started", "")
    C.add("seal time precedes the run start (plan.json)", seal["sealed_at"].replace("+0530", "") < started.replace("+0530", ""),
          f"sealed {seal['sealed_at']}, run started {started}")
    corr = corruptions(D, eval1, boot=False) if do_corrupt else []
    d = D["dir"]
    inputs = {os.path.relpath(os.path.join(d, f), PKG): sha(os.path.join(d, f))
              for f in ("plan.json", "progress.jsonl", "analysis.json")}
    inputs["results/freeze-amendment2.json"] = sha(os.path.join(PKG, "results/freeze-amendment2.json"))
    inputs["results/extension/eval1/progress.jsonl"] = sha(os.path.join(PKG, "results/extension/eval1/progress.jsonl"))
    h = hashlib.sha256()
    for a in sorted(D["npz"]):
        h.update(sha(os.path.join(d, "scores", f"mccatch-a{a:04d}.npz")).encode())
    inputs[f"{os.path.relpath(d, PKG)}/scores/*.npz (sha256 of the sorted per-file hashes)"] = h.hexdigest()
    rec = {"validator": "validate/validate_amendment2.py", "run": run, "amendment": "AMENDMENT-2.md",
           "independence": "imports numpy only; no module from src/ or scripts/ and no toolkit module",
           "inputs": inputs, "passed": C.ok and all(t["rejected"] for t in corr),
           "checks": C.items, "corruption_tests": corr,
           "recomputed": {"primary_endpoint": primary,
                          "definition": "verdict of Isolation Forest minus McCatch miss rate at the 1% budget along MG-t look-alike (batch) share, first adjacent change"},
           "bootstrap": {"resamples": BOOT, "seed": BOOT_SEED, "tolerance": BOOT_TOL,
                         "note": "independent resampling stream; the producer's seed 11,000,000 stream is not reused"}}
    with open(os.path.join(PKG, out), "x") as f:
        json.dump(rec, f, indent=1)
    n_ok = sum(c["ok"] for c in C.items)
    print(f"checks {n_ok} of {len(C.items)} passed; corruptions rejected {sum(t['rejected'] for t in corr)} of {len(corr)}; "
          f"passed={rec['passed']}")
    for c in C.items:
        if not c["ok"]:
            print("FAIL", c["name"], c["detail"])
    for t in corr:
        if not t["rejected"]:
            print("NOT REJECTED", t["name"])
    print("primary", json.dumps(primary))
    sys.exit(0 if rec["passed"] else 1)


if __name__ == "__main__":
    main()
