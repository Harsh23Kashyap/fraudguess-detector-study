"""Declared post-hoc re-analysis of eval1 from stored progress.jsonl (fix round 1, ruling 1).

Usage: environment/.venv/bin/python scripts/reanalyze_ruling1.py
Writes results/ruling1-reanalysis.json (refuses to overwrite). Not part of any seal: it reads the stored
per-replicate fields only. Budgets that need per-card scores (0.1%, 1%, tie bounds) come from the
AMENDMENT-2 re-scoring block instead.
"""
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(PKG))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

BOOT, SEED = 10_000, 12_000_000


def boot(m, pl, rng):
    m, pl = np.asarray(m, float), np.asarray(pl, float)
    idx = rng.integers(0, len(m), size=(BOOT, len(m)))
    r = m[idx].sum(1) / pl[idx].sum(1)
    return [float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))]


def main():
    recs = [json.loads(x) for x in open(os.path.join(PKG, "results/extension/eval1/progress.jsonl"))]
    rng = np.random.default_rng(SEED)
    cells = {}
    for r in recs:
        cells.setdefault((r["block"], r["kind"], r["size"], r["group"], r["jitter"]), []).append(r)
    out = {"label": "declared post-hoc re-analysis of stored eval1 fields", "source": "results/extension/eval1/progress.jsonl",
           "boot_resamples": BOOT, "cells": []}
    for key, rs in sorted(cells.items(), key=lambda kv: str(kv[0])):
        rs = sorted(rs, key=lambda x: x["replicate"])
        n = sorted({x["n_cards"] for x in rs})
        c = {"block": key[0], "kind": key[1], "size": key[2], "group": key[3], "jitter": key[4], "replicates": len(rs),
             "n_cards": n, "top100_fraction": [100 / v for v in n], "top1000_fraction": [1000 / v for v in n],
             "mccatch_distinct_scores": {"min": min(x["mccatch_n_distinct_scores"] for x in rs),
                                         "median": float(np.median([x["mccatch_n_distinct_scores"] for x in rs])),
                                         "max": max(x["mccatch_n_distinct_scores"] for x in rs)}}
        if key[1] != "none":
            pl = [x["planted"] for x in rs]
            c["planted_cards"] = int(sum(pl))
            for det in ("mccatch", "iforest", "region_rule"):
                c[f"{det}_best_rank"] = [x[f"{det}_planted_best_rank"] for x in rs]
                for k in (100, 1000):
                    m = [x[f"{det}_miss{k}"] for x in rs]
                    c[f"{det}_miss{k}"] = {"rate": float(sum(m) / sum(pl)), "cluster_boot_95": boot(m, pl, rng),
                                           "replicates_with_zero_misses": int(sum(v == 0 for v in m)),
                                           "replicates_all_missed": int(sum(v == p for v, p in zip(m, pl)))}
        out["cells"].append(c)
    with integrity.open_new(os.path.join(PKG, "results/ruling1-reanalysis.json")) as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
