"""AMENDMENT-2 run: look-alike share, positive-gap jitter and budget-fraction sweep, plus a re-scoring of
eval1 cells on their own seeds (percentile budgets, tie bounds, a jitter contrast on the same replicates).

Usage: environment/.venv/bin/python scripts/run_amendment2.py <run_name> [--workers 6] [--resume]
       environment/.venv/bin/python scripts/run_amendment2.py <name> --dev --limit N   (development seeds,
       written to private/scratch/a2-dev/, allowed before the seal)
Checks results/freeze.json and results/freeze-amendment2.json, refuses to reuse a run directory unless
--resume (then it skips replicates already in progress.jsonl and keeps every earlier receipt), writes one
JSON line per replicate, one gzip receipt per McCatch call and the McCatch score vector per replicate.
"""
import argparse
import gzip
import hashlib
import io
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(PKG))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "scripts"))
import fgsim  # noqa: E402
import fgsim_a2  # noqa: E402
import run_extension as sealed  # noqa: E402  (sealed runner: cohort, seeds and scorers of eval1)
from prt import integrity  # noqa: E402

FRACTIONS = (0.001, 0.0025, 0.005, 0.01, 0.02, 0.05)
FIXED_KS = (100, 1000)
TIE_DRAWS = 20
IFOREST_SEEDS = 5
BG, PLANT, DET, TIE = 7_000_000, 8_000_000, 9_000_000, 10_000_000
DEV_OFFSET = -6_500_000  # development seeds 500,000 + i etc., below every evaluation seed
REPS = 15
DEFAULT_MIX = (0.10, 0.05, 0.0)  # recurring, small-amount, batch (MG-t look-alike)

# Sweep cells: (axis, kind, jitter, recurring, small, batch)
SWEEP = (
    [("batch", "MG-t", 0, 0.10, 0.05, b) for b in (0.0, 0.01, 0.02, 0.05, 0.10)]
    + [("recurring", "MG-$", 0, r, 0.05, 0.0) for r in (0.0, 0.05, 0.10, 0.20)]
    + [("small", "Small-$", 0, 0.10, s, 0.0) for s in (0.0, 0.025, 0.05, 0.10)]
    + [("jitter", "MG-t", j, 0.10, 0.05, b) for b in (0.0, 0.05) for j in (1, 2, 5, 10)]
)
# Re-scored eval1 cells: (label, kind, size, group, eval1 jitter, planted jitter)
RESCORE = (
    ("primary", "MG-t", 40, 20, 0, 0),
    ("mg_dollar", "MG-$", 40, 20, 0, 0),
    ("small_dollar", "Small-$", 40, 20, 0, 0),
    ("mgt_j10", "MG-t", 40, 20, 10, 10),
    ("mgt_j10_seeds_j0", "MG-t", 40, 20, 10, 0),
)


def cohort():
    eval1 = sealed.replicate_plan()
    plan, a = [], 0
    for label, kind, size, group, ej, pj in RESCORE:
        rs = [p["replicate"] for p in eval1 if p["block"] == "types" and p["kind"] == kind and p["size"] == size
              and p["group"] == group and p["jitter"] == ej]
        for r in rs:
            plan.append({"a2": a, "block": "rescore", "cell": label, "kind": kind, "size": size, "group": group,
                         "jitter": pj, "eval1_replicate": r, "same_as_eval1": ej == pj})
            a += 1
    for axis, kind, j, rec, sm, b in SWEEP:
        for i in range(REPS):
            plan.append({"a2": a, "block": "sweep", "axis": axis, "kind": kind, "size": 40, "group": 20, "jitter": j,
                         "recurring": rec, "small": sm, "batch": b, "cell_rep": i})
            a += 1
    return plan


def budgets(n_cards):
    ks = {f"f{f:g}": max(1, int(round(f * n_cards))) for f in FRACTIONS}
    ks.update({f"k{k}": k for k in FIXED_KS})
    return ks


def build(item, dev):
    off = DEV_OFFSET if dev else 0
    if item["block"] == "rescore":
        r = item["eval1_replicate"]
        bg, kind_of = fgsim.background(sealed.N_CARDS, sealed.BG_SEED + r, return_kind=True)
        data, planted = fgsim.plant(bg, item["kind"], item["size"], item["group"], item["jitter"], sealed.PLANT_SEED + r)
        return data, planted, kind_of
    i = item["cell_rep"]
    bg, kind_of = fgsim_a2.background(sealed.N_CARDS, BG + off + i, item["recurring"], item["small"], item["batch"])
    data, planted = fgsim_a2.plant_positive(bg, item["kind"], item["size"], item["group"], item["jitter"],
                                            PLANT + off + i)
    return data, planted, kind_of


def run_one(job):
    out, item, dev = job
    a = item["a2"]
    t0 = time.time()
    data, planted, kind_of = build(item, dev)
    ids, feats = fgsim.features(data)
    is_p = np.isin(ids, planted)
    X = fgsim.log_features(feats)
    rec = dict(item, n_cards=int(len(ids)), n_tx=int(len(data[0])), planted=int(is_p.sum()),
               honest_kind_counts=np.bincount(kind_of, minlength=4).tolist())
    if item["block"] == "rescore":
        r = item["eval1_replicate"]
        scores, _ = sealed.scorers(feats, r)
        if item["kind"] in ("MG-t", "Small-$"):
            _, feats10 = fgsim.features(data, resolution=10)
            scores["region_rule_res10"] = [fgsim.score_region_rule(feats10)]
    else:
        seeds = [DET + (DEV_OFFSET if dev else 0) + 10 * item["cell_rep"] + s for s in range(IFOREST_SEEDS)]
        scores = {"iforest": [fgsim.score_iforest(X, s) for s in seeds],
                  "iforest_pairs": [fgsim_a2.score_iforest_pairs(X, s) for s in seeds],
                  "ecod": [fgsim.score_ecod(X)],
                  "region_rule": [fgsim.score_region_rule(feats)]}
    t1 = time.time()
    scores["mccatch"] = [mccatch_with_receipt(X, out, a)]
    rec["seconds_fast"] = round(t1 - t0, 2)
    rec["seconds_mccatch"] = round(time.time() - t1, 2)
    if item["block"] == "rescore":
        # the sealed miss loop with the sealed tie stream, to compare with eval1 field by field
        rng = np.random.default_rng(sealed.TIE_SEED + item["eval1_replicate"])
        for name, runs in scores.items():
            for k in sealed.KS:
                rec[f"sealed_{name}_miss{k}_per_seed"] = [fgsim.miss_at_k(s, is_p, k, rng)[0] for s in runs]
    rng = np.random.default_rng(TIE + (DEV_OFFSET if dev else 0) + a)
    ks = budgets(len(ids))
    rec["budgets"] = ks
    honest = np.full(len(ids), -1)
    honest[: len(kind_of)] = kind_of
    for name, runs in scores.items():
        per = {}
        for label, k in ks.items():
            lo, hi, mean, draws = [], [], [], []
            for s in runs:
                b = fgsim_a2.miss_bounds(s, is_p, k)
                d = fgsim_a2.miss_draws(s, is_p, k, rng, TIE_DRAWS)
                lo.append(b[0]); hi.append(b[1]); mean.append(float(np.mean(d))); draws.append(d)
            per[label] = {"lo": lo, "hi": hi, "draw_mean": mean}
            if len(runs) == 1:
                per[label]["draws"] = draws[0]
        rec[f"{name}_budget"] = per
        rec[f"{name}_n_distinct_scores"] = int(len(np.unique(runs[0])))
        g, q = fgsim_a2.tie_ranks(runs[0], is_p)
        rec[f"{name}_planted_greater"] = g.tolist()
        rec[f"{name}_planted_geq"] = q.tolist()
        top = np.argsort(-runs[0], kind="stable")
        rec[f"{name}_top_honest_kinds"] = {lab: np.bincount(honest[top[:k]][honest[top[:k]] >= 0], minlength=4).tolist()
                                           for lab, k in ks.items() if lab in ("f0.001", "f0.01", "k1000")}
    with integrity.open_new(os.path.join(out, "scores", f"mccatch-a{a:04d}.npz"), "xb") as f:
        buf = io.BytesIO()
        np.savez_compressed(buf, scores=scores["mccatch"][0], planted=np.flatnonzero(is_p))
        f.write(buf.getvalue())
    return rec


def mccatch_with_receipt(X, out, a):
    path = os.path.join(out, "receipts", f"mccatch-a{a:04d}.json.gz")
    n = 1
    while os.path.exists(path):  # a resumed replicate keeps the earlier attempt's receipt
        n += 1
        path = os.path.join(out, "receipts", f"mccatch-a{a:04d}.attempt{n}.json.gz")
    t0 = time.time()
    try:
        s = fgsim.score_mccatch(X, sealed.CLASSES, sealed.JARS, heap="4G")
        status, err = "ok", ""
    except Exception as exc:
        s, status, err = None, "error", repr(exc)
    with integrity.open_new(path, "xb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
        gz.write(json.dumps({"status": status, "error": err, "seconds": round(time.time() - t0, 3),
                             "n_points": int(len(X)), "jars": [os.path.basename(j) for j in sealed.JARS],
                             "scores_sha256": None if s is None else
                             hashlib.sha256(np.ascontiguousarray(s).tobytes()).hexdigest()}).encode())
    if s is None:
        raise RuntimeError(err)
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--dev", action="store_true", help="development seeds, output under private/scratch/a2-dev")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--only", default=None, help="comma-separated a2 ids (dev only)")
    a = ap.parse_args()
    plan = cohort()
    if a.dev:
        out = os.path.join(PKG, "private/scratch/a2-dev", a.run)
        if a.only:
            keep = {int(x) for x in a.only.split(",")}
            plan = [p for p in plan if p["a2"] in keep]
        plan = plan[: a.limit]
    else:
        if a.only or a.limit:
            sys.exit("--only and --limit are for --dev runs")
        for seal in ("results/freeze.json", "results/freeze-amendment2.json"):
            if not os.path.exists(os.path.join(PKG, seal)):
                sys.exit(f"no seal: {seal} is missing")
            changed = integrity.check_seal(PKG, seal)
            if changed:
                sys.exit(f"seal broken ({seal}): " + "; ".join(changed))
        out = os.path.join(PKG, "results/amendment2", a.run)
    prog = os.path.join(out, "progress.jsonl")
    done = set()
    if os.path.exists(out):
        if not a.resume:
            sys.exit(f"refusing to overwrite {out} (use --resume to continue it)")
        if os.path.exists(prog):
            done = {json.loads(line)["a2"] for line in open(prog) if line.strip()}
    else:
        os.makedirs(os.path.join(out, "receipts"))
        os.makedirs(os.path.join(out, "scores"))
        with integrity.open_new(os.path.join(out, "plan.json")) as f:
            json.dump({"n_replicates": len(plan), "sweep": SWEEP, "rescore": RESCORE, "fractions": FRACTIONS,
                       "tie_draws": TIE_DRAWS, "dev": a.dev, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, f)
    todo = [p for p in plan if p["a2"] not in done]
    with open(os.path.join(out, "starts.log"), "a") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')} start: {len(done)} done, {len(todo)} to run\n")
    with Pool(a.workers) as pool:
        for rec in pool.imap_unordered(run_one, [(out, it, a.dev) for it in todo]):
            integrity.append_progress(prog, rec)
            print(f"a2 {rec['a2']} {rec['block']} {rec['kind']} done", flush=True)
    with open(os.path.join(out, "starts.log"), "a") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')} finished\n")


if __name__ == "__main__":
    main()
