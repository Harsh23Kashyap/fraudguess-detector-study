"""Compare two AMENDMENT-2 runs field by field under the amendment's rerun tolerance (everything exact
except timings). Imports no package module.

Usage: python3 validate/compare_rerun_a2.py <first run> <rerun> <out.json>
Writes <out.json> exclusively (refuses to overwrite) and exits 1 on any difference.
"""
import gzip
import hashlib
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMING = ("seconds_fast", "seconds_mccatch")


def walk(a, b, path, diffs, counter):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                diffs.append({"field": f"{path}.{k}", "first": k in a, "rerun": k in b, "kind": "missing key"})
            else:
                walk(a[k], b[k], f"{path}.{k}", diffs, counter)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            diffs.append({"field": path, "kind": "length", "first": len(a), "rerun": len(b)})
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{path}[{i}]", diffs, counter)
    else:
        counter[0] += 1
        if a != b:
            diffs.append({"field": path, "first": a, "rerun": b})


def load_run(run):
    d = os.path.join(PKG, "results/amendment2", run)
    recs = {}
    for line in open(os.path.join(d, "progress.jsonl")):
        if line.strip():
            r = json.loads(line)
            recs[r["a2"]] = r
    return d, recs


def main():
    first, rerun, out = sys.argv[1:4]
    d1, r1 = load_run(first)
    d2, r2 = load_run(rerun)
    diffs, counter = [], [0]
    if set(r1) != set(r2):
        diffs.append({"field": "replicate ids", "first": len(r1), "rerun": len(r2)})
    for a in sorted(set(r1) & set(r2)):
        x = {k: v for k, v in r1[a].items() if k not in TIMING}
        y = {k: v for k, v in r2[a].items() if k not in TIMING}
        walk(x, y, f"progress[a2={a}]", diffs, counter)
    n_fields = counter[0]

    n_vec = n_vec_eq = n_rc = n_rc_eq = 0
    for a in sorted(set(r1) & set(r2)):
        with np.load(os.path.join(d1, "scores", f"mccatch-a{a:04d}.npz")) as z1, \
                np.load(os.path.join(d2, "scores", f"mccatch-a{a:04d}.npz")) as z2:
            n_vec += 1
            if np.array_equal(z1["scores"], z2["scores"]) and np.array_equal(z1["planted"], z2["planted"]) \
                    and z1["scores"].dtype == z2["scores"].dtype:
                n_vec_eq += 1
            else:
                diffs.append({"field": f"scores/mccatch-a{a:04d}.npz", "kind": "score vector differs"})
        g1 = json.loads(gzip.open(os.path.join(d1, "receipts", f"mccatch-a{a:04d}.json.gz")).read())
        g2 = json.loads(gzip.open(os.path.join(d2, "receipts", f"mccatch-a{a:04d}.json.gz")).read())
        n_rc += 1
        k1 = {k: v for k, v in g1.items() if k != "seconds"}
        k2 = {k: v for k, v in g2.items() if k != "seconds"}
        if k1 == k2:
            n_rc_eq += 1
        else:
            diffs.append({"field": f"receipts/mccatch-a{a:04d}.json.gz", "kind": "receipt differs (timing excluded)"})
    attempts = sorted(f for f in os.listdir(os.path.join(d2, "receipts")) if ".attempt" in f)

    an1 = json.load(open(os.path.join(d1, "analysis.json")))
    an2 = json.load(open(os.path.join(d2, "analysis.json")))
    an1.pop("run", None)
    an2.pop("run", None)
    c2 = [0]
    walk(an1, an2, "analysis", diffs, c2)
    p1 = json.load(open(os.path.join(d1, "plan.json")))
    p2 = json.load(open(os.path.join(d2, "plan.json")))
    for p in (p1, p2):
        p.pop("started", None)
    c3 = [0]
    walk(p1, p2, "plan", diffs, c3)

    def sha(p):
        return hashlib.sha256(open(p, "rb").read()).hexdigest()

    rec = {"label": "clean rerun", "amendment": "AMENDMENT-2.md", "first_run": f"results/amendment2/{first}",
           "rerun": f"results/amendment2/{rerun}",
           "environment": "fresh uv venv at private/build/venv-" + rerun + " (outside environment/, removed after the run), "
                          "UV_NO_CACHE=1, PYTHONDONTWRITEBYTECODE=1, PYTHONPYCACHEPREFIX in a new temp dir; McCatch recompiled "
                          "from source into private/build/rerun-" + rerun + "/classes and byte-compared with the classes the runner loads",
           "commands": [
               "cd ../../toolkit && PRT_HEAVY_GB=8 python3 -m prt heavy -- "
               f"/bin/bash <pkg>/scripts/rerun_clean_a2.sh {rerun}",
               f"python3 validate/compare_rerun_a2.py {first} {rerun} <out>",
               f"python3 validate/validate_amendment2.py {rerun} <validation out>"],
           "compared": ["progress.jsonl: every field of every replicate except timings",
                        "scores/*.npz: McCatch score vector and planted indices, array-equal",
                        "receipts/*.json.gz: every field except seconds", "analysis.json: every field except run",
                        "plan.json: every field except started"],
           "excluded_fields": list(TIMING) + ["receipt seconds", "analysis.run", "plan.started"],
           "tolerances": {"all compared fields": "exact (AMENDMENT-2 Rerun tolerance)"},
           "counts": {"replicates_first": len(r1), "replicates_rerun": len(r2), "progress_fields_compared": n_fields,
                      "score_vectors": n_vec, "score_vectors_identical": n_vec_eq, "receipts": n_rc,
                      "receipts_identical": n_rc_eq, "rerun_attempt_receipts": len(attempts),
                      "analysis_fields_compared": c2[0], "plan_fields_compared": c3[0]},
           "inputs": {os.path.relpath(os.path.join(d, f), PKG): sha(os.path.join(d, f))
                      for d in (d1, d2) for f in ("progress.jsonl", "analysis.json", "plan.json")},
           "matched": not diffs, "differences": diffs[:200], "n_differences": len(diffs)}
    with open(os.path.join(PKG, out), "x") as f:
        json.dump(rec, f, indent=1)
    print(f"matched={rec['matched']} differences={len(diffs)} progress fields {n_fields}, vectors {n_vec_eq}/{n_vec}, "
          f"receipts {n_rc_eq}/{n_rc}, analysis fields {c2[0]}")
    sys.exit(0 if rec["matched"] else 1)


if __name__ == "__main__":
    main()
