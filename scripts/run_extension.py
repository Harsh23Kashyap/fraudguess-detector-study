"""Sealed extension run: planted lockstep bursts on FraudGuess features, five scorers, evaluation seeds only.

Usage: environment/.venv/bin/python scripts/run_extension.py <run_name> [--workers 4]
Checks the seal in results/freeze.json, refuses to reuse results/extension/<run_name>/, writes one JSON line
per replicate to progress.jsonl and keeps a gzip receipt for every McCatch call.
"""
import argparse
import glob
import gzip
import hashlib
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
import fgsim  # noqa: E402
from prt import integrity  # noqa: E402

CLASSES = os.path.join(PKG, "private/build/mccatch/classes")
JARS = sorted(glob.glob(os.path.join(ROOT, "cache/jars/*.jar")))
N_CARDS = 20000
KS = (100, 1000)
IFOREST_SEEDS = 5
BG_SEED, PLANT_SEED, DET_SEED, TIE_SEED = 2_000_000, 3_000_000, 4_000_000, 5_000_000

# (block, kind, size, group, jitter, replicates)
CELLS = (
    [("types", k, s, 20, j, 30 if (k, s, j) == ("MG-t", 40, 0) else 15)
     for k in ("MG-t", "Small-$") for s in (10, 40) for j in (0, 10)]
    + [("types", "MG-$", s, 20, 0, 15) for s in (10, 40)]
    + [("group", "MG-t", 40, g, 0, 30 if g == 1 else 15) for g in (1, 5, 50)]
    + [("null", "none", 0, 0, 0, 15)]
)


def replicate_plan():
    plan, r = [], 0
    for cell in CELLS:
        for i in range(cell[5]):
            plan.append({"replicate": r, "block": cell[0], "kind": cell[1], "size": cell[2], "group": cell[3],
                         "jitter": cell[4], "cell_rep": i})
            r += 1
    return plan


def scorers(feats, r):
    X = fgsim.log_features(feats)
    Xd = np.column_stack([X, fgsim.diagonal_offsets(feats)])
    seeds = [DET_SEED + 10 * r + s for s in range(IFOREST_SEEDS)]
    return {
        "iforest": [fgsim.score_iforest(X, s) for s in seeds],
        "iforest_diag": [fgsim.score_iforest(Xd, s) for s in seeds],
        "ecod": [fgsim.score_ecod(X)],
        "region_rule": [fgsim.score_region_rule(feats)],
    }, X


def run_one(job):
    out, item = job
    r = item["replicate"]
    t0 = time.time()
    bg, kind_of = fgsim.background(N_CARDS, BG_SEED + r, return_kind=True)
    if item["kind"] == "none":
        data, planted = bg, np.array([], dtype=np.int64)
    else:
        data, planted = fgsim.plant(bg, item["kind"], item["size"], item["group"], item["jitter"], PLANT_SEED + r)
    ids, feats = fgsim.features(data)
    is_p = np.isin(ids, planted)
    scores, X = scorers(feats, r)
    if item["kind"] == "MG-t" or item["kind"] == "Small-$":
        _, feats10 = fgsim.features(data, resolution=10)
        scores["region_rule_res10"] = [fgsim.score_region_rule(feats10)]
    t1 = time.time()
    receipt = os.path.join(out, "receipts", f"mccatch-r{r:04d}.json.gz")
    scores["mccatch"] = [mccatch_with_receipt(X, receipt)]
    rng = np.random.default_rng(TIE_SEED + r)
    rec = dict(item, n_cards=int(len(ids)), n_tx=int(len(data[0])), seconds_fast=round(t1 - t0, 2),
               seconds_mccatch=round(time.time() - t1, 2))
    honest_kind = np.full(len(ids), -1)
    honest_kind[: len(kind_of)] = kind_of
    for name, runs in scores.items():
        for k in KS:
            misses = [fgsim.miss_at_k(s, is_p, k, rng)[0] for s in runs]
            rec[f"{name}_miss{k}"] = float(np.mean(misses))
            rec[f"{name}_miss{k}_per_seed"] = misses
            top = np.argsort(-runs[0], kind="stable")[:k]
            rec[f"{name}_top{k}_honest_kinds"] = np.bincount(honest_kind[top][honest_kind[top] >= 0],
                                                             minlength=3).tolist()
        rec[f"{name}_n_distinct_scores"] = int(len(np.unique(runs[0])))
        if is_p.any():
            ranks = (-runs[0]).argsort(kind="stable").argsort()
            rec[f"{name}_planted_best_rank"] = int(ranks[is_p].min())
    rec["planted"] = int(is_p.sum())
    return rec


def mccatch_with_receipt(X, receipt):
    t0 = time.time()
    try:
        s = fgsim.score_mccatch(X, CLASSES, JARS, heap="4G")
        status, err = "ok", ""
    except Exception as exc:
        s, status, err = None, "error", repr(exc)
    with integrity.open_new(receipt, "xb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
        gz.write(json.dumps({"status": status, "error": err, "seconds": round(time.time() - t0, 3),
                             "n_points": int(len(X)), "jars": [os.path.basename(j) for j in JARS],
                             "scores_sha256": None if s is None else
                             hashlib.sha256(np.ascontiguousarray(s).tobytes()).hexdigest()}).encode())
    if s is None:
        raise RuntimeError(err)
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=None, help="first N replicates only (smoke test)")
    a = ap.parse_args()
    if not os.path.exists(os.path.join(PKG, "results/freeze.json")):
        sys.exit("no seal: results/freeze.json is missing")
    changed = integrity.check_seal(PKG)
    if changed:
        sys.exit("seal broken: " + "; ".join(changed))
    out = os.path.join(PKG, "results/extension", a.run)
    if os.path.exists(out):
        sys.exit(f"refusing to overwrite {out}")
    os.makedirs(os.path.join(out, "receipts"))
    plan = replicate_plan()[: a.limit]
    with integrity.open_new(os.path.join(out, "plan.json")) as f:
        json.dump({"n_replicates": len(plan), "cells": CELLS, "n_cards": N_CARDS, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, f)
    prog = os.path.join(out, "progress.jsonl")
    with Pool(a.workers) as pool:
        for rec in pool.imap_unordered(run_one, [(out, it) for it in plan]):
            integrity.append_progress(prog, rec)
            print(f"replicate {rec['replicate']} {rec['kind']} size={rec['size']} group={rec['group']} done", flush=True)


if __name__ == "__main__":
    main()
