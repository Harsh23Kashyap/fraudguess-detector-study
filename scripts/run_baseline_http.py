"""Baseline: the authors' McCatch on the released HTTP file, scored by ELKI and by scikit-learn.

Usage: environment/.venv/bin/python scripts/run_baseline_http.py <run_name>
Writes results/baseline/<run_name>/ and refuses to run if that directory exists.
"""
import glob
import json
import os
import re
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(PKG))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

DATA = os.path.join(PKG, "private/third_party/mccatch-raw/datasets/vectorial/benchmark/http_preprocessed.csv")
CLASSES = os.path.join(PKG, "private/build/mccatch/classes")
JARS = sorted(glob.glob(os.path.join(ROOT, "cache/jars/*.jar")))


def mccatch_cmd(data, outdir, heap="16G"):
    cp = ":".join([CLASSES] + JARS)
    return ["java", f"-Xmx{heap}", "-cp", cp, "elki.application.KDDCLIApplication",
            "-algorithm", "outlier.distance.McCatch", "-time", "-dbc.in", data,
            "-parser.labelIndices", "3", "-mccatch.a", "15", "-mccatch.b", "0.1", "-mccatch.c", "0.1",
            "-mccatch.output", "0", "-resulthandler", "ResultWriter", "-out", outdir]


def parse_scores(outdir, n):
    scores = np.full(n, np.nan)
    pat = re.compile(r"^ID=(\d+) .* McCatch score per point=(\S+)$")
    with open(os.path.join(outdir, "McCatch score per point Order.txt")) as f:
        for line in f:
            m = pat.match(line.strip())
            if m:
                scores[int(m.group(1)) - 1] = float(m.group(2))
    return scores


def parse_elki_auroc(outdir):
    with open(os.path.join(outdir, "Evaluation of Ranking.txt")) as f:
        for line in f:
            if line.startswith("Evaluation measures AUROC"):
                return float(line.split()[-1])
    return None


def parse_microclusters(stdout):
    clusters = {}
    for line in stdout.splitlines():
        if line.startswith("mj"):
            j, idx, s = line[2:].split(",")
            clusters.setdefault(int(j), {"ids": [], "score": float(s)})["ids"].append(int(idx))
    return clusters


def main(run_name):
    out = os.path.join(PKG, "results/baseline", run_name)
    if os.path.exists(out):
        sys.exit(f"refusing to overwrite {out}")
    os.makedirs(out)
    elki_out = os.path.join(out, "elki")
    rec = integrity.run_with_receipt(mccatch_cmd(DATA, elki_out), os.path.join(out, "receipt.json.gz"),
                                     timeout=3600, inputs=[DATA])
    if rec["returncode"] != 0:
        sys.exit(f"McCatch failed, see {out}/receipt.json.gz")
    labels = pd.read_csv(DATA)["_class"].to_numpy()
    scores = parse_scores(elki_out, len(labels))
    clusters = parse_microclusters(rec["stdout"])
    nonsingle = []
    for j, c in sorted(clusters.items(), key=lambda kv: -kv[1]["score"]):
        if len(c["ids"]) > 1:
            lab = labels[c["ids"]]
            nonsingle.append({"cluster": j, "size": len(c["ids"]), "labelled_1": int(lab.sum()), "score": c["score"]})
    runtime = re.findall(r"McCatch\.runtime: (\d+) ms", rec["stdout"] + rec["stderr"])
    summary = {
        "run": run_name, "n_points": int(len(labels)), "n_labelled_1": int(labels.sum()),
        "scores_missing": int(np.isnan(scores).sum()),
        "auroc_elki": parse_elki_auroc(elki_out),
        "auroc_sklearn_ties_averaged": float(roc_auc_score(labels, np.nan_to_num(scores, nan=-np.inf))),
        "n_distinct_scores": int(len(np.unique(scores))),
        "n_microclusters_total": len(clusters), "nonsingleton_microclusters": nonsingle,
        "points_flagged_in_any_microcluster": int(sum(len(c["ids"]) for c in clusters.values())),
        "labelled_1_flagged": int(labels[[i for c in clusters.values() for i in c["ids"]]].sum()),
        "mccatch_runtime_ms": int(runtime[0]) if runtime else None, "wall_seconds": rec["seconds"],
        "data_sha256": rec["input_sha256"][DATA],
    }
    with integrity.open_new(os.path.join(out, "summary.json")) as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
