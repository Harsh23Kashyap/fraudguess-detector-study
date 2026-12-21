"""Compare a clean rerun with the sealed run under PROTOCOL.md "Rerun tolerance".

Usage: environment/.venv/bin/python validate/compare_rerun.py <original_run> <rerun_run>
Writes results/rerun.json (refuses to overwrite). Imports no package module.

Rules: every miss count, composition, rank and distinct-score count in progress.jsonl must match exactly;
every McCatch per-point score vector must match exactly (receipt sha256); analysis.json and
analysis-boot10k.json must match to 1e-9 in every number and exactly in every string. Timings are excluded.
"""
import gzip
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMING = {"seconds_fast", "seconds_mccatch"}
TOL = 1e-9


def walk(a, b, path, diffs, ignore=()):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k in ignore:
                continue
            if k not in a or k not in b:
                diffs.append({"path": f"{path}.{k}", "original": a.get(k, "<absent>"), "rerun": b.get(k, "<absent>")})
            else:
                walk(a[k], b[k], f"{path}.{k}", diffs, ignore)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            diffs.append({"path": path, "original": f"len {len(a)}", "rerun": f"len {len(b)}"})
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{path}[{i}]", diffs, ignore)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        if abs(a - b) > TOL:
            diffs.append({"path": path, "original": a, "rerun": b})
    elif a != b:
        diffs.append({"path": path, "original": a, "rerun": b})


def load(run):
    d = os.path.join(PKG, "results/extension", run)
    rows = {}
    for line in open(os.path.join(d, "progress.jsonl")):
        r = json.loads(line)
        rows[r["replicate"]] = r
    rec = {}
    for name in sorted(os.listdir(os.path.join(d, "receipts"))):
        with gzip.open(os.path.join(d, "receipts", name)) as f:
            rec[name] = json.load(f)
    return d, rows, rec, json.load(open(os.path.join(d, "analysis.json"))), \
        json.load(open(os.path.join(d, "analysis-boot10k.json"))), json.load(open(os.path.join(d, "plan.json")))


def main(orig, new):
    out_path = os.path.join(PKG, "results/rerun.json")
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {out_path}")
    d1, rows1, rec1, an1, b1, plan1 = load(orig)
    d2, rows2, rec2, an2, b2, plan2 = load(new)
    diffs = []
    walk({k: v for k, v in plan1.items() if k != "started"}, {k: v for k, v in plan2.items() if k != "started"},
         "plan", diffs)
    walk({str(k): v for k, v in rows1.items()}, {str(k): v for k, v in rows2.items()}, "progress", diffs, TIMING)
    for name in sorted(set(rec1) | set(rec2)):
        a, b = rec1.get(name, {}), rec2.get(name, {})
        for key in ("status", "error", "n_points", "jars", "scores_sha256"):
            if a.get(key) != b.get(key):
                diffs.append({"path": f"receipts.{name}.{key}", "original": a.get(key), "rerun": b.get(key)})
    walk(dict(an1, run=None), dict(an2, run=None), "analysis", diffs)
    walk(dict(b1, run=None), dict(b2, run=None), "analysis-boot10k", diffs)
    logs = os.path.join(PKG, "results/rerun-logs")
    read = lambda n: open(os.path.join(logs, n)).read().strip() if os.path.exists(os.path.join(logs, n)) else "missing"
    matched = not diffs
    miss_fields = sum(1 for r in rows1.values() for k in r if "_miss" in k)
    result = {
        "label": "clean rerun",
        "environment": "fresh venv environment/.venv-rerun built by uv sync --frozen with UV_NO_CACHE=1 and --no-cache; "
                       "PYTHONDONTWRITEBYTECODE=1 and an empty PYTHONPYCACHEPREFIX; McCatch recompiled with javac into "
                       f"private/build/rerun-{new}/classes and compared byte for byte with the classes the sealed runner loads "
                       f"({read(new + '.classes-compare.txt')}); versions {read(new + '.versions.txt')}",
        "original_run": f"results/extension/{orig}", "rerun_dir": f"results/extension/{new}",
        "commands": [
            f"cd ../../toolkit && python3 -m prt heavy -- /bin/bash <pkg>/scripts/rerun_clean.sh {new}",
            f"<pkg>/environment/.venv/bin/python <pkg>/validate/compare_rerun.py {orig} {new}"],
        "compared": ["plan.json except started", "progress.jsonl every field of every replicate (keyed by replicate id)",
                     "receipts status, error, n_points, jars, scores_sha256 (McCatch per-point scores)",
                     "analysis.json every field", "analysis-boot10k.json every field"],
        "excluded_fields": ["plan.started", "progress.seconds_fast", "progress.seconds_mccatch", "receipts.seconds",
                            "analysis.run", "analysis-boot10k.run"],
        "tolerances": {"miss counts, compositions, ranks, score hashes, strings": "exact",
                       "every other number (rates, Wilson and bootstrap intervals)": TOL},
        "counts": {"replicates": [len(rows1), len(rows2)], "receipts": [len(rec1), len(rec2)],
                   "miss_fields_compared": miss_fields,
                   "mccatch_score_vectors_identical": sum(1 for n in rec1 if rec2.get(n, {}).get("scores_sha256") ==
                                                          rec1[n].get("scores_sha256"))},
        "primary": {"original": an1.get("primary"), "rerun": an2.get("primary")},
        "matched": matched,
        "differences": diffs[:200],
        "n_differences": len(diffs),
    }
    with open(out_path, "x") as f:
        json.dump(result, f, indent=1)
    print(f"matched={matched} differences={len(diffs)} miss_fields={miss_fields} "
          f"identical_mccatch_vectors={result['counts']['mccatch_score_vectors_identical']}/{len(rec1)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
