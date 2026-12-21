"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed."""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
RUN = "results/extension/eval1"
RERUN = "results/extension/eval2"

# The cases the bench offers: each is a planted cell that a claim in claims.json speaks about.
CASES = [
    (7, "mgt-40-g20", ["C2", "C3", "C4", "C5", "C12"]),
    (0, "mgt-40-g1", ["C8"]),
    (1, "mgt-40-g5", ["C8"]),
    (2, "mgt-40-g50", ["C8"]),
    (8, "mgt-40-jitter10", ["C9"]),
    (4, "mgd-40-g20", ["C6"]),
    (11, "small-40-g20", ["C7"]),
]
DETECTORS = ["iforest", "iforest_diag", "ecod", "mccatch", "region_rule"]
A2_RUN = "results/amendment2/a2run1"
A2_BUDGETS = ["f0.001", "f0.0025", "f0.005", "f0.01", "f0.02", "f0.05"]
A2_DETECTORS = ["iforest", "mccatch"]
# the sweep cells the flip chart and the jitter strip read (indexes into analysis.json sweep_cells)
A2_FLIP_CELLS = [0, 1, 2, 3, 4]
A2_JITTER_CELLS = [0, 5, 7, 9, 11]
BUDGETS = [100, 1000]


GLOB_NOTE = " (sha256 of the sorted per-file hashes)"


def sha256(path):
    if path.endswith(GLOB_NOTE):
        # the AMENDMENT-2 validator hashes its score folder as the sha256 of the per-file hex digests in name order
        import glob
        files = sorted(glob.glob(path[: -len(GLOB_NOTE)]))
        assert files, f"no files for {path}"
        return hashlib.sha256("".join(sha256(f) for f in files).encode()).hexdigest()
    if os.path.isdir(path):
        # the validator hashes a folder as the bytes of its files in name order
        return hashlib.sha256(b"".join(open(os.path.join(path, n), "rb").read() for n in sorted(os.listdir(path)))).hexdigest()
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def check_validations():
    names = sorted(f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json"))
    assert names, "no validation results"
    for name in names:
        rec = json.load(open(os.path.join(PKG, "results", name)))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            assert sha256(os.path.join(PKG, rel)) == digest, f"{rel} changed after {name}"
    rerun = json.load(open(os.path.join(PKG, "results", "rerun.json")))
    assert rerun["matched"] is True and rerun["n_differences"] == 0, "the clean rerun did not match"
    return names, rerun


def rows_of(run):
    return [json.loads(line) for line in open(os.path.join(PKG, run, "progress.jsonl")) if line.strip()]


def key(c):
    return (c["block"], c["kind"], c["size"], c["group"], c["jitter"])


def case_record(cell, case_id, claim_ids, rows):
    mine = sorted((r for r in rows if key(r) == key(cell)), key=lambda r: r["cell_rep"])
    assert len(mine) == cell["replicates"], f"{case_id}: {len(mine)} rows for {cell['replicates']} replicates"
    out = {
        "id": case_id, "kind": cell["kind"], "size": cell["size"], "group": cell["group"], "jitter": cell["jitter"],
        "replicates": cell["replicates"], "planted_cards": cell["planted_cards"], "claim_ids": claim_ids, "scores": {},
        "per_replicate": [],
    }
    for d in DETECTORS:
        for b in BUDGETS:
            s = cell[f"{d}_miss{b}"]
            out["scores"][f"{d}_miss{b}"] = {"misses": s["misses"], "rate": s["rate"], "wilson": s["wilson"], "cluster_boot": s["cluster_boot"]}
    for r in mine:
        out["per_replicate"].append({"replicate": r["replicate"], "cell_rep": r["cell_rep"], "planted": r["planted"],
                                     **{f"{d}_miss{b}": r[f"{d}_miss{b}"] for d in DETECTORS for b in BUDGETS}})
    return out


def a2_cell(cell):
    keep = ("rate", "cluster_boot_95")
    return {
        "batch": cell["batch"], "jitter": cell["jitter"], "kind": cell["kind"], "replicates": cell["replicates"],
        "planted_cards": cell["planted_cards"],
        "rates": {d: {b: {k: cell["rates"][d][b][k] for k in keep} for b in A2_BUDGETS} for d in A2_DETECTORS},
        "contrast": {b: {k: cell["contrast_iforest_minus_mccatch"][b][k] for k in ("difference", "cluster_boot_95", "verdict")} for b in A2_BUDGETS},
    }


def amendment2_block():
    a2 = json.load(open(os.path.join(PKG, A2_RUN, "analysis.json")))
    val = json.load(open(os.path.join(PKG, "results", "amendment2-validation.json")))
    assert val["passed"] is True and all(t["rejected"] for t in val["corruption_tests"])
    cells = a2["sweep_cells"]
    for i in A2_FLIP_CELLS:
        assert cells[i]["axis"] == "batch" and cells[i]["jitter"] == 0
    for i in A2_JITTER_CELLS:
        assert cells[i]["batch"] == 0.0 and cells[i]["kind"] == "MG-t"
    rule = a2["flip_rules"]["mgt_lookalike_share"]
    return {
        "run": A2_RUN, "budgets": A2_BUDGETS, "cohort_cards": 20020,
        "checks": len(val["checks"]), "corruptions_rejected": sum(1 for t in val["corruption_tests"] if t["rejected"]),
        "flip_cells": A2_FLIP_CELLS, "jitter_cells": A2_JITTER_CELLS,
        "flip": [a2_cell(cells[i]) for i in A2_FLIP_CELLS],
        "flip_rule": {b: {k: rule[b][k] for k in ("levels", "verdicts", "flip_between")} for b in A2_BUDGETS},
        "jitter": [a2_cell(cells[i]) for i in A2_JITTER_CELLS],
    }


def main():
    validations, rerun = check_validations()
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    analysis = json.load(open(os.path.join(PKG, RUN, "analysis.json")))
    boot10k = json.load(open(os.path.join(PKG, RUN, "analysis-boot10k.json")))
    baseline = json.load(open(os.path.join(PKG, "results", "baseline", "run1", "summary.json")))
    rows = rows_of(RUN)
    data = {
        "schema": 1, "package_version": "1.0.0", "run": RUN, "rerun": RERUN,
        "claims": [{k: c[k] for k in ("id", "text", "display_values")} for c in claims],
        "validations": validations,
        "rerun_check": {"matched": rerun["matched"], "n_differences": rerun["n_differences"],
                        "miss_fields_compared": rerun["counts"]["miss_fields_compared"],
                        "mccatch_score_vectors_identical": rerun["counts"]["mccatch_score_vectors_identical"]},
        "primary": {k: analysis["primary"][k] for k in ("replicates", "planted_cards", "iforest_rate", "mccatch_rate", "difference", "cluster_boot_95", "margin", "verdict")},
        "primary_boot10k": boot10k["contrasts"]["MG-t"]["cluster_boot_95"],
        "cases": [case_record(analysis["cells"][i], cid, ids, rows) for i, cid, ids in CASES],
        "null": {d: analysis["null"][d]["top100_honest_kinds_sum"] for d in ("iforest", "ecod", "mccatch", "region_rule")},
        "baseline": {k: baseline[k] for k in ("n_points", "n_labelled_1", "auroc_elki")},
    }
    data["baseline"]["attack_microcluster"] = max((m for m in baseline["nonsingleton_microclusters"] if m["labelled_1"] == m["size"]), key=lambda m: m["size"])
    data["amendment2"] = amendment2_block()
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, separators=(",", ":"))  # compact: the page waits on this file
    print("wrote", os.path.relpath(OUT, PKG), "with", len(data["cases"]), "cases")


if __name__ == "__main__":
    main()
