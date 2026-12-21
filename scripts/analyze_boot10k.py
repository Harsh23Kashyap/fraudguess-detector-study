"""AMENDMENT-1 supplementary analysis: the sealed quantities with 10,000 replicate resamples.

Usage: environment/.venv/bin/python scripts/analyze_boot10k.py <run_name>
Reads results/extension/<run_name>/progress.jsonl, writes analysis-boot10k.json next to it (never overwrites).
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_extension as ax  # noqa: E402

N = 10_000
SEED = 6_100_000


def main(run):
    d = os.path.join(ax.PKG, "results/extension", run)
    recs = [json.loads(line) for line in open(os.path.join(d, "progress.jsonl"))]
    rng = np.random.default_rng(SEED)
    out = {"run": run, "amendment": "AMENDMENT-1.md", "resamples": N, "seed": SEED, "n_replicates": len(recs),
           "contrasts": {}, "cells": []}
    for kind in ("MG-t", "MG-$", "Small-$"):
        prim = sorted([r for r in recs if r["block"] == "types" and r["kind"] == kind and r["size"] == 40
                       and r["jitter"] == 0], key=lambda x: x["replicate"])
        if not prim:
            continue
        pl = [x["planted"] for x in prim]
        a, b = [x["iforest_miss1000"] for x in prim], [x["mccatch_miss1000"] for x in prim]
        ci = ax.paired_boot(a, b, pl, rng, n=N)
        discordant = sum(1 for x in prim for s in x["iforest_miss1000_per_seed"]
                         if s != x["mccatch_miss1000_per_seed"][0])
        out["contrasts"][kind] = {"replicates": len(prim), "planted_cards": int(sum(pl)),
                                  "difference": float((sum(a) - sum(b)) / sum(pl)), "cluster_boot_95": ci,
                                  "replicate_seed_pairs_differing": discordant, "verdict": ax.verdict(ci, discordant)}
    cells = {}
    for r in recs:
        if r["kind"] != "none":
            cells.setdefault((r["block"], r["kind"], r["size"], r["group"], r["jitter"]), []).append(r)
    for key, rs in sorted(cells.items(), key=lambda kv: str(kv[0])):
        rs = sorted(rs, key=lambda x: x["replicate"])
        planted = [x["planted"] for x in rs]
        cell = {"block": key[0], "kind": key[1], "size": key[2], "group": key[3], "jitter": key[4],
                "replicates": len(rs), "planted_cards": int(sum(planted))}
        for det in ax.DETECTORS:
            for k in (100, 1000):
                col = f"{det}_miss{k}"
                if col in rs[0]:
                    m = [x[col] for x in rs]
                    cell[col] = {"rate": float(np.sum(m)) / sum(planted),
                                 "cluster_boot": ax.cluster_boot(m, planted, rng, n=N)}
        out["cells"].append(cell)
    with ax.integrity.open_new(os.path.join(d, "analysis-boot10k.json")) as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out["contrasts"], indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
