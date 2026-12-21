"""Check a case record downloaded from the bench. Usage, from the package folder: python3 website/tools/check_export.py <file.json>

Ties the record to the site's data.json by its hash, checks the claim ids against claims.json, and recomputes every
number from the validated run record (analysis.json and progress.jsonl), not from data.json. Exit 0 on PASS, 1 on FAIL.
"""
import hashlib
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def main(path):
    rec = json.load(open(path))
    problems = []
    data_path = next(p for p in (os.path.join(PKG, "website", "dist", "data.json"), os.path.join(PKG, "website", "public", "data.json")) if os.path.exists(p))
    data = json.load(open(data_path))
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data.json does not match its own hash")
    if rec.get("schema") != 1 or rec.get("package_version") != data["package_version"]:
        problems.append("schema or package version differs")
    if rec.get("data_sha256") != data["data_sha256"]:
        problems.append("data_sha256 is not this site's data")
    claim_ids = {c["id"] for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    if not rec.get("claim_ids") or not set(rec["claim_ids"]) <= claim_ids:
        problems.append(f"unknown claim ids: {sorted(set(rec.get('claim_ids', [])) - claim_ids)}")

    case = next((c for c in data["cases"] if c["id"] == rec.get("case_id")), None)
    if case is None:
        problems.append(f"case {rec.get('case_id')} is not on the bench")
        return report(problems)
    budget = rec.get("budget")
    if budget not in (100, 1000):
        problems.append(f"budget {budget} is not 100 or 1000")
        return report(problems)

    run = data["run"]
    cell = next(c for c in json.load(open(os.path.join(PKG, run, "analysis.json")))["cells"]
                if (c["kind"], c["size"], c["group"], c["jitter"]) == (case["kind"], case["size"], case["group"], case["jitter"]))
    rows = sorted((r for r in (json.loads(x) for x in open(os.path.join(PKG, run, "progress.jsonl")) if x.strip())
                   if (r["block"], r["kind"], r["size"], r["group"], r["jitter"]) == (cell["block"], cell["kind"], cell["size"], cell["group"], cell["jitter"])),
                  key=lambda r: r["cell_rep"])
    for f in ("kind", "size", "group", "jitter", "replicates", "planted_cards"):
        if rec["case"].get(f) != cell[f]:
            problems.append(f"case.{f} differs from the run record")
    for side in ("a", "b"):
        s = rec[side]
        name = f"{s['detector']}_miss{budget}"
        if name not in cell:
            problems.append(f"{side}: unknown detector {s['detector']}")
            continue
        total = sum(r[name] for r in rows)
        if abs(total - s["misses"]) > 1e-9 or abs(total / cell["planted_cards"] - s["rate"]) > 1e-12:
            problems.append(f"{side}: misses or rate do not recompute from progress.jsonl")
        for f in ("misses", "rate", "wilson", "cluster_boot"):
            if cell[name][f] != s[f]:
                problems.append(f"{side}.{f} differs from analysis.json")
    if abs(rec["difference"] - (rec["a"]["rate"] - rec["b"]["rate"])) > 1e-12:
        problems.append("difference is not a.rate minus b.rate")
    if len(rec["per_replicate"]) != len(rows):
        problems.append("per_replicate length differs")
    for r, p in zip(rows, rec["per_replicate"]):
        want = (r["replicate"], r["planted"], r[f"{rec['a']['detector']}_miss{budget}"], r[f"{rec['b']['detector']}_miss{budget}"])
        if (p["replicate"], p["planted"], p["a"], p["b"]) != want:
            problems.append(f"replicate {p['replicate']} differs")
    return report(problems, rec)


def report(problems, rec=None):
    for p in problems:
        print("FAIL", p)
    if not problems:
        print(f"export check PASS: case {rec['case_id']}, top {rec['budget']}, {rec['a']['detector']} vs {rec['b']['detector']}, {len(rec['per_replicate'])} replicates recomputed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
