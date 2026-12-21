"""Development slice only (background seed 1000, injection seeds 1000+): can the design resolve the endpoint?

Usage: environment/.venv/bin/python scripts/dev_check.py <run_name>
"""
import glob
import json
import os
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(PKG))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
sys.path.insert(0, os.path.join(PKG, "src"))
import fgsim  # noqa: E402
from prt import integrity  # noqa: E402

CLASSES = os.path.join(PKG, "private/build/mccatch/classes")
JARS = sorted(glob.glob(os.path.join(ROOT, "cache/jars/*.jar")))
N_CARDS = 20000
CELLS = [("MG-t", s, j) for s in (10, 40) for j in (0, 10)] + [("MG-$", s, 0) for s in (10, 40)] + \
        [("Small-$", s, 0) for s in (10, 40)]
GROUPS = (1, 20, 50)
REPS = 2


def detectors(feats, seed):
    X = fgsim.log_features(feats)
    t0 = time.time()
    out = {"iforest": fgsim.score_iforest(X, seed), "ecod": fgsim.score_ecod(X),
           "region_rule": fgsim.score_region_rule(feats)}
    t1 = time.time()
    out["mccatch"] = fgsim.score_mccatch(X, CLASSES, JARS)
    return out, {"fast_s": round(t1 - t0, 2), "mccatch_s": round(time.time() - t1, 2)}


def main(run):
    out = os.path.join(PKG, "results/dev", run)
    if os.path.exists(out):
        sys.exit(f"refusing to overwrite {out}")
    os.makedirs(out)
    prog = os.path.join(out, "progress.jsonl")
    bg = fgsim.background(N_CARDS, seed=1000)
    ids, feats = fgsim.features(bg)
    scores, secs = detectors(feats, 1000)
    rng = np.random.default_rng(7)
    null = {}
    for name, s in scores.items():
        null[name] = {"top100_min_n_tx": float(feats[np.argsort(-s)[:100], 0].min())}
    integrity.append_progress(prog, {"null": null, "n_cards": len(ids), "n_tx": int(len(bg[0])), **secs})
    for kind, size, jitter in CELLS:
        for g in GROUPS:
            for r in range(REPS):
                seed = 1000 + 1000 * CELLS.index((kind, size, jitter)) + 100 * g + r
                data, planted = fgsim.plant(bg, kind, size, g, jitter, seed)
                ids, feats = fgsim.features(data)
                is_p = np.isin(ids, planted)
                scores, secs = detectors(feats, seed)
                rec = {"kind": kind, "size": size, "jitter": jitter, "group": g, "rep": r, "seed": seed, **secs}
                for name, s in scores.items():
                    for k in (100, 1000):
                        rec[f"{name}_miss{k}"] = fgsim.miss_at_k(s, is_p, k, rng)[0]
                integrity.append_progress(prog, rec)
                print(json.dumps(rec), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
