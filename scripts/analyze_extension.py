"""Analysis fixed at the seal: per-cell miss rates, Wilson intervals, cluster bootstrap over replicates.

Usage: environment/.venv/bin/python scripts/analyze_extension.py <run_name>
Reads results/extension/<run_name>/progress.jsonl, writes analysis.json next to it (never overwrites).
"""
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

DETECTORS = ("iforest", "iforest_diag", "ecod", "region_rule", "region_rule_res10", "mccatch")
BOOT = 2000
BOOT_SEED = 6_000_000
MARGIN = 0.10
DISCORDANT_FLOOR = 10


def cluster_boot(misses, planted, rng, n=BOOT):
    """Percentile interval for a pooled miss rate, resampling replicates (the clusters)."""
    misses, planted = np.asarray(misses, float), np.asarray(planted, float)
    idx = rng.integers(0, len(misses), size=(n, len(misses)))
    rates = misses[idx].sum(1) / planted[idx].sum(1)
    return [float(np.percentile(rates, 2.5)), float(np.percentile(rates, 97.5))]


def paired_boot(a, b, planted, rng, n=BOOT):
    a, b, planted = (np.asarray(x, float) for x in (a, b, planted))
    idx = rng.integers(0, len(a), size=(n, len(a)))
    d = (a[idx].sum(1) - b[idx].sum(1)) / planted[idx].sum(1)
    return [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]


def verdict(ci, discordant):
    if -MARGIN < ci[0] and ci[1] < MARGIN:
        return "tie (interval inside the margin)"
    if discordant < DISCORDANT_FLOOR:
        return "inconclusive (fewer than 10 differing replicate-seed pairs)"
    if ci[0] > MARGIN:
        return "iforest misses more (interval above the margin)"
    if ci[1] < -MARGIN:
        return "iforest misses fewer (interval below minus the margin)"
    return "inconclusive"


def main(run):
    d = os.path.join(PKG, "results/extension", run)
    recs = [json.loads(line) for line in open(os.path.join(d, "progress.jsonl"))]
    rng = np.random.default_rng(BOOT_SEED)
    cells = {}
    for r in recs:
        if r["kind"] == "none":
            continue
        cells.setdefault((r["block"], r["kind"], r["size"], r["group"], r["jitter"]), []).append(r)
    out = {"run": run, "n_replicates": len(recs), "cells": []}
    for key, rs in sorted(cells.items(), key=lambda kv: str(kv[0])):
        rs = sorted(rs, key=lambda x: x["replicate"])
        planted = [x["planted"] for x in rs]
        cell = {"block": key[0], "kind": key[1], "size": key[2], "group": key[3], "jitter": key[4],
                "replicates": len(rs), "planted_cards": int(sum(planted))}
        for det in DETECTORS:
            for k in (100, 1000):
                col = f"{det}_miss{k}"
                if col not in rs[0]:
                    continue
                m = [x[col] for x in rs]
                x = float(np.sum(m))
                cell[col] = {"misses": x, "rate": x / sum(planted), "wilson": fgsim.wilson(round(x), sum(planted)),
                             "cluster_boot": cluster_boot(m, planted, rng)}
        out["cells"].append(cell)
    for kind in ("MG-t", "MG-$", "Small-$"):
        prim = sorted([r for r in recs if r["block"] == "types" and r["kind"] == kind and r["size"] == 40
                       and r["jitter"] == 0], key=lambda x: x["replicate"])
        if not prim:
            continue
        pl = [x["planted"] for x in prim]
        a, b = [x["iforest_miss1000"] for x in prim], [x["mccatch_miss1000"] for x in prim]
        ci = paired_boot(a, b, pl, rng)
        discordant = sum(1 for x in prim for s in x["iforest_miss1000_per_seed"]
                         if s != x["mccatch_miss1000_per_seed"][0])
        out["primary" if kind == "MG-t" else f"secondary_contrast_{kind}"] = {
            "definition": f"iforest minus mccatch miss rate at top 1000, {kind}, size 40, jitter 0, group 20",
            "replicates": len(prim), "planted_cards": int(sum(pl)),
            "iforest_rate": float(sum(a) / sum(pl)), "mccatch_rate": float(sum(b) / sum(pl)),
            "difference": float((sum(a) - sum(b)) / sum(pl)), "cluster_boot_95": ci, "margin": MARGIN,
            "replicate_seed_pairs_differing": discordant, "verdict": verdict(ci, discordant),
        }
    null = [r for r in recs if r["kind"] == "none"]
    out["null"] = {det: {"top100_honest_kinds_sum": np.sum([r[f"{det}_top100_honest_kinds"] for r in null], 0).tolist()}
                   for det in DETECTORS if null and f"{det}_top100_honest_kinds" in null[0]}
    with integrity.open_new(os.path.join(d, "analysis.json")) as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out.get("primary"), indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
