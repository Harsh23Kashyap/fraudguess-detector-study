"""AMENDMENT-2 analysis, sealed with the amendment before the run.

Usage: environment/.venv/bin/python scripts/analyze_amendment2.py <run_name> [--dev]
Reads results/amendment2/<run>/progress.jsonl (and eval1's progress and receipts for the re-scoring
checks), writes analysis.json next to it and refuses to overwrite.
"""
import argparse
import gzip
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(PKG))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
sys.path.insert(0, os.path.join(PKG, "src"))
import fgsim  # noqa: E402
from prt import integrity  # noqa: E402

BOOT, BOOT_SEED = 10_000, 11_000_000
MARGIN, FLOOR = 0.10, 10
PRIMARY_BUDGET = "f0.01"
DETS = ("iforest", "iforest_pairs", "iforest_diag", "ecod", "region_rule", "region_rule_res10", "mccatch")


def miss(r, det, b, field="draw_mean"):
    """Mean over seeds of the per-seed value (tie-break draw mean, or the lo / hi tie bound)."""
    return float(np.mean(r[f"{det}_budget"][b][field]))


def boot_rate(m, pl, rng):
    m, pl = np.asarray(m, float), np.asarray(pl, float)
    idx = rng.integers(0, len(m), size=(BOOT, len(m)))
    rates = m[idx].sum(1) / pl[idx].sum(1)
    return [float(np.percentile(rates, 2.5)), float(np.percentile(rates, 97.5))]


def boot_diff(a, b, pl, rng):
    a, b, pl = (np.asarray(x, float) for x in (a, b, pl))
    idx = rng.integers(0, len(a), size=(BOOT, len(a)))
    d = (a[idx].sum(1) - b[idx].sum(1)) / pl[idx].sum(1)
    return [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]


def verdict(ci, discordant):
    if -MARGIN < ci[0] and ci[1] < MARGIN:
        return "tie"
    if discordant < FLOOR:
        return "inconclusive"
    if ci[0] > MARGIN:
        return "iforest misses more"
    if ci[1] < -MARGIN:
        return "mccatch misses more"
    return "inconclusive"


def cell_summary(rs, rng):
    pl = [r["planted"] for r in rs]
    out = {"replicates": len(rs), "planted_cards": int(sum(pl)),
           "mccatch_distinct_scores": [int(min(r["mccatch_n_distinct_scores"] for r in rs)),
                                       float(np.median([r["mccatch_n_distinct_scores"] for r in rs])),
                                       int(max(r["mccatch_n_distinct_scores"] for r in rs))],
           "mccatch_best_rank_median": float(np.median([min(r["mccatch_planted_greater"]) for r in rs])),
           "rates": {}, "contrast_iforest_minus_mccatch": {}}
    budgets = list(rs[0]["mccatch_budget"])
    for det in DETS:
        if f"{det}_budget" not in rs[0]:
            continue
        out["rates"][det] = {}
        for b in budgets:
            m = [miss(r, det, b) for r in rs]
            lo = [miss(r, det, b, "lo") for r in rs]
            hi = [miss(r, det, b, "hi") for r in rs]
            out["rates"][det][b] = {"misses": float(sum(m)), "rate": float(sum(m) / sum(pl)),
                                    "tie_bounds": [float(sum(lo) / sum(pl)), float(sum(hi) / sum(pl))],
                                    "wilson": list(fgsim.wilson(round(sum(m)), sum(pl))),
                                    "cluster_boot_95": boot_rate(m, pl, rng)}
    for b in budgets:
        a = [miss(r, "iforest", b) for r in rs]
        c = [miss(r, "mccatch", b) for r in rs]
        ci = boot_diff(a, c, pl, rng)
        disc = sum(1 for r in rs for s in r["iforest_budget"][b]["draw_mean"]
                   if s != r["mccatch_budget"][b]["draw_mean"][0])
        out["contrast_iforest_minus_mccatch"][b] = {"difference": float((sum(a) - sum(c)) / sum(pl)),
                                                    "cluster_boot_95": ci, "replicate_seed_pairs_differing": disc,
                                                    "verdict": verdict(ci, disc)}
    return out


def flip(levels, cells, b):
    """Verdicts along an axis and the first adjacent pair of levels where the verdict changes."""
    vs = [cells[lv]["contrast_iforest_minus_mccatch"][b]["verdict"] for lv in levels]
    for i in range(1, len(vs)):
        if vs[i] != vs[i - 1]:
            return {"levels": levels, "verdicts": vs, "flip_between": [levels[i - 1], levels[i]],
                    "from": vs[i - 1], "to": vs[i]}
    return {"levels": levels, "verdicts": vs, "flip_between": None, "from": vs[0], "to": vs[0]}


def paired_jitter(base, other, det, b, rng):
    """Paired difference in miss rate, jitter level minus jitter 0, same cell_rep (same background)."""
    bi = {r["cell_rep"]: r for r in base}
    rs = sorted(other, key=lambda r: r["cell_rep"])
    pl = [r["planted"] for r in rs]
    a = [miss(r, det, b) for r in rs]
    z = [miss(bi[r["cell_rep"]], det, b) for r in rs]
    return {"difference": float((sum(a) - sum(z)) / sum(pl)), "cluster_boot_95": boot_diff(a, z, pl, rng)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--dev", action="store_true")
    a = ap.parse_args()
    d = os.path.join(PKG, "private/scratch/a2-dev" if a.dev else "results/amendment2", a.run)
    recs = [json.loads(line) for line in open(os.path.join(d, "progress.jsonl")) if line.strip()]
    rng = np.random.default_rng(BOOT_SEED)
    out = {"run": a.run, "n_replicates": len(recs), "boot_resamples": BOOT, "primary_budget": PRIMARY_BUDGET}

    sweep = {}
    for r in recs:
        if r["block"] == "sweep":
            sweep.setdefault((r["axis"], r["kind"], r["jitter"], r["recurring"], r["small"], r["batch"]), []).append(r)
    cells = {k: cell_summary(sorted(v, key=lambda r: r["cell_rep"]), rng) for k, v in sorted(sweep.items())}
    out["sweep_cells"] = [dict(zip(("axis", "kind", "jitter", "recurring", "small", "batch"), k), **v)
                          for k, v in cells.items()]
    budgets = list(recs[0]["mccatch_budget"])

    def axis_cells(axis, kind, key):
        sel = {k: v for k, v in cells.items() if k[0] == axis and k[1] == kind and k[2] == 0}
        return {k[key]: v for k, v in sel.items()}

    out["flip_rules"] = {}
    for name, axis, kind, key in (("mgt_lookalike_share", "batch", "MG-t", 5),
                                  ("mgdollar_recurring_share", "recurring", "MG-$", 3),
                                  ("smalldollar_small_share", "small", "Small-$", 4)):
        ac = axis_cells(axis, kind, key)
        if len(ac) < 2:
            continue
        levels = sorted(ac)
        out["flip_rules"][name] = {b: flip(levels, ac, b) for b in budgets}
    if "mgt_lookalike_share" in out["flip_rules"]:
        out["primary"] = {"definition": "MG-t size 40, group 20, jitter 0: verdict of iforest minus mccatch miss "
                                        "rate at the 1% budget along the honest MG-t look-alike share; flip point "
                                        "= first adjacent pair of shares where the verdict changes",
                          **out["flip_rules"]["mgt_lookalike_share"][PRIMARY_BUDGET]}

    out["jitter"] = {}
    for b_share in (0.0, 0.05):
        base = sweep.get(("batch", "MG-t", 0, 0.10, 0.05, b_share), [])
        for j in (1, 2, 5, 10):
            other = sweep.get(("jitter", "MG-t", j, 0.10, 0.05, b_share), [])
            if base and other:
                out["jitter"][f"batch{b_share:g}_j{j}"] = {
                    det: {b: paired_jitter(base, other, det, b, rng) for b in budgets}
                    for det in ("mccatch", "iforest", "region_rule")}

    resc = {}
    for r in recs:
        if r["block"] == "rescore":
            resc.setdefault(r["cell"], []).append(r)
    out["rescore"] = {}
    if resc and not a.dev:
        e1 = os.path.join(PKG, "results/extension/eval1")
        ev = {json.loads(line)["replicate"]: json.loads(line) for line in open(os.path.join(e1, "progress.jsonl"))}
        checks = {"replicates": 0, "mccatch_hash_equal": 0, "sealed_miss_fields": 0, "sealed_miss_fields_equal": 0}
        for r in (x for v in resc.values() for x in v if x["same_as_eval1"]):
            r1 = r["eval1_replicate"]
            checks["replicates"] += 1
            with gzip.open(os.path.join(e1, "receipts", f"mccatch-r{r1:04d}.json.gz")) as f:
                old = json.loads(f.read())["scores_sha256"]
            with gzip.open(os.path.join(d, "receipts", f"mccatch-a{r['a2']:04d}.json.gz")) as f:
                new = json.loads(f.read())["scores_sha256"]
            checks["mccatch_hash_equal"] += int(old == new)
            for key, val in r.items():
                if key.startswith("sealed_"):
                    checks["sealed_miss_fields"] += 1
                    checks["sealed_miss_fields_equal"] += int(ev[r1].get(key[len("sealed_"):]) == val)
        out["rescore_checks"] = checks
    for label, rs in sorted(resc.items()):
        out["rescore"][label] = cell_summary(sorted(rs, key=lambda r: r["eval1_replicate"]), rng)
    if "mgt_j10" in resc and "mgt_j10_seeds_j0" in resc:
        j10 = {r["eval1_replicate"]: r for r in resc["mgt_j10"]}
        rs = sorted(resc["mgt_j10_seeds_j0"], key=lambda r: r["eval1_replicate"])
        pl = [r["planted"] for r in rs]
        out["rescore_jitter_paired"] = {}
        for det in ("mccatch", "iforest", "region_rule"):
            out["rescore_jitter_paired"][det] = {}
            for b in budgets:
                hi = [miss(j10[r["eval1_replicate"]], det, b) for r in rs]
                lo = [miss(r, det, b) for r in rs]
                out["rescore_jitter_paired"][det][b] = {"j10_minus_j0": float((sum(hi) - sum(lo)) / sum(pl)),
                                                        "cluster_boot_95": boot_diff(hi, lo, pl, rng)}
    with integrity.open_new(os.path.join(d, "analysis.json")) as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out.get("primary"), indent=1))


if __name__ == "__main__":
    main()
