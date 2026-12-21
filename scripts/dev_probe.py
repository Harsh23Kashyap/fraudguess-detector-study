"""Short development probe (background seed 1000, injection seeds 1100+), run when the heavy queue was full.

Usage: environment/.venv/bin/python scripts/dev_probe.py <run_name>
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dev_check  # noqa: E402
from dev_check import PKG, fgsim, integrity  # noqa: E402

PROBE = [("MG-$", 40, 20, 0), ("Small-$", 40, 20, 0), ("MG-t", 40, 1, 0), ("MG-t", 40, 1, 0), ("MG-t", 40, 20, 10)]


def main(run):
    out = os.path.join(PKG, "results/dev", run)
    if os.path.exists(out):
        sys.exit(f"refusing to overwrite {out}")
    os.makedirs(out)
    bg = fgsim.background(dev_check.N_CARDS, seed=1000)
    rng = np.random.default_rng(8)
    for i, (kind, size, g, jitter) in enumerate(PROBE):
        seed = 1100 + i
        data, planted = fgsim.plant(bg, kind, size, g, jitter, seed)
        ids, feats = fgsim.features(data)
        is_p = np.isin(ids, planted)
        scores, secs = dev_check.detectors(feats, seed)
        Xd = np.column_stack([fgsim.log_features(feats), fgsim.diagonal_offsets(feats)])
        scores["iforest_diag"] = fgsim.score_iforest(Xd, seed)
        rec = {"kind": kind, "size": size, "group": g, "jitter": jitter, "seed": seed, **secs}
        for name, s in scores.items():
            for k in (100, 1000):
                rec[f"{name}_miss{k}"] = fgsim.miss_at_k(s, is_p, k, rng)[0]
        integrity.append_progress(os.path.join(out, "progress.jsonl"), rec)
        print(json.dumps(rec), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
