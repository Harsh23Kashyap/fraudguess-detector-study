"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")


def load(rel):
    return json.load(open(os.path.join(PKG, rel)))


def main():
    data = json.load(open(DIST))
    problems = []
    claims = {c["id"]: c for c in load("claims.json")["claims"]}
    if sorted(c["id"] for c in data["claims"]) != sorted(claims):
        problems.append("claim ids differ from claims.json")
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif src["text"] != c["text"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")

    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the body")

    run = data["run"]
    analysis = load(f"{run}/analysis.json")
    rows = [json.loads(x) for x in open(os.path.join(PKG, run, "progress.jsonl")) if x.strip()]
    for k, v in data["primary"].items():
        if analysis["primary"][k] != v:
            problems.append(f"primary.{k} differs")
    if load(f"{run}/analysis-boot10k.json")["contrasts"]["MG-t"]["cluster_boot_95"] != data["primary_boot10k"]:
        problems.append("primary_boot10k differs")

    cells = analysis["cells"]
    for case in data["cases"]:
        match = [c for c in cells if (c["kind"], c["size"], c["group"], c["jitter"]) == (case["kind"], case["size"], case["group"], case["jitter"])]
        if len(match) != 1:
            problems.append(f"case {case['id']}: {len(match)} matching cells")
            continue
        cell = match[0]
        for f in ("replicates", "planted_cards"):
            if cell[f] != case[f]:
                problems.append(f"case {case['id']}.{f} differs")
        for name, s in case["scores"].items():
            for f in ("misses", "rate", "wilson", "cluster_boot"):
                if cell[name][f] != s[f]:
                    problems.append(f"case {case['id']} {name}.{f} differs")
        mine = sorted((r for r in rows if (r["block"], r["kind"], r["size"], r["group"], r["jitter"]) == (cell["block"], cell["kind"], cell["size"], cell["group"], cell["jitter"])), key=lambda r: r["cell_rep"])
        if len(mine) != len(case["per_replicate"]):
            problems.append(f"case {case['id']}: per_replicate length differs")
        for r, p in zip(mine, case["per_replicate"]):
            for f, v in p.items():
                if r[f] != v:
                    problems.append(f"case {case['id']} replicate {p['replicate']}.{f} differs")
        for name in case["scores"]:
            total = sum(p[name] for p in case["per_replicate"])
            if abs(total - case["scores"][name]["misses"]) > 1e-9:
                problems.append(f"case {case['id']} {name}: replicate sum {total} is not the cell total")
        for cid in case["claim_ids"]:
            if cid not in claims:
                problems.append(f"case {case['id']} cites unknown claim {cid}")

    for d, v in data["null"].items():
        if analysis["null"][d]["top100_honest_kinds_sum"] != v:
            problems.append(f"null.{d} differs")
    base = load("results/baseline/run1/summary.json")
    for k in ("n_points", "n_labelled_1", "auroc_elki"):
        if base[k] != data["baseline"][k]:
            problems.append(f"baseline.{k} differs")
    if max((m for m in base["nonsingleton_microclusters"] if m["labelled_1"] == m["size"]), key=lambda m: m["size"]) != data["baseline"]["attack_microcluster"]:
        problems.append("baseline.attack_microcluster differs")
    rerun = load("results/rerun.json")
    if (rerun["matched"], rerun["n_differences"]) != (data["rerun_check"]["matched"], data["rerun_check"]["n_differences"]):
        problems.append("rerun_check differs")

    a2 = data.get("amendment2")
    if not a2:
        problems.append("amendment2 block missing")
    else:
        src = load(f"{a2['run']}/analysis.json")
        cells = src["sweep_cells"]
        for name, idx in (("flip", a2["flip_cells"]), ("jitter", a2["jitter_cells"])):
            if len(idx) != len(a2[name]):
                problems.append(f"amendment2.{name}: {len(a2[name])} cells for {len(idx)} indexes")
            for i, c in zip(idx, a2[name]):
                cell = cells[i]
                for f in ("batch", "jitter", "kind", "replicates", "planted_cards"):
                    if cell[f] != c[f]:
                        problems.append(f"amendment2.{name}[{i}].{f} differs")
                for d, by_b in c["rates"].items():
                    for b, r in by_b.items():
                        for k, v in r.items():
                            if cell["rates"][d][b][k] != v:
                                problems.append(f"amendment2.{name}[{i}] {d} {b} {k} differs")
                for b, r in c["contrast"].items():
                    for k, v in r.items():
                        if cell["contrast_iforest_minus_mccatch"][b][k] != v:
                            problems.append(f"amendment2.{name}[{i}] contrast {b} {k} differs")
        rule = src["flip_rules"]["mgt_lookalike_share"]
        for b, r in a2["flip_rule"].items():
            for k, v in r.items():
                if rule[b][k] != v:
                    problems.append(f"amendment2.flip_rule {b} {k} differs")
        val = load("results/amendment2-validation.json")
        if (len(val["checks"]), sum(1 for t in val["corruption_tests"] if t["rejected"])) != (a2["checks"], a2["corruptions_rejected"]):
            problems.append("amendment2 validation counts differ")

    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS", f"({len(data['cases'])} cases, {sum(len(c['per_replicate']) for c in data['cases'])} replicate rows)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
