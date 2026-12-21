"""Independent validator for the sealed extension run.

Written from PROTOCOL.md, AMENDMENT-1.md and the raw run outputs only; it imports no package module.
Usage: environment/.venv/bin/python validate/validate_extension.py <run_name> <record_name>
Writes results/<record_name>-validation.json and refuses to overwrite it.

What is checked:
- hashes: run outputs against results/extension-run.json (eval1 only), sealed files against results/freeze.json;
- the cohort: every cell, replicate count and replicate id that PROTOCOL.md fixes, in its order;
- per-replicate identities: planted = group size, cards = 20,000 + planted, seed counts, means, bounds,
  top-k composition and best rank, budget monotonicity, one McCatch receipt per replicate;
- recomputation of every per-cell miss count, rate and Wilson interval, the primary endpoint and both
  secondary contrasts with the protocol's verdict rule, the null-block flags, and our own cluster bootstrap
  (10,000 resamples, a seed the producer never used) against the reported percentile intervals;
- planted corruptions, each of which must be rejected by the content checks alone (hashes switched off).
"""
import copy
import gzip
import hashlib
import json
import math
import os
import random
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# PROTOCOL.md "Evaluation cohort", in the order the protocol lists the blocks.
COHORT = (
    [("types", "MG-t", 10, 20, 0, 15), ("types", "MG-t", 10, 20, 10, 15),
     ("types", "MG-t", 40, 20, 0, 30), ("types", "MG-t", 40, 20, 10, 15),
     ("types", "Small-$", 10, 20, 0, 15), ("types", "Small-$", 10, 20, 10, 15),
     ("types", "Small-$", 40, 20, 0, 15), ("types", "Small-$", 40, 20, 10, 15),
     ("types", "MG-$", 10, 20, 0, 15), ("types", "MG-$", 40, 20, 0, 15),
     ("group", "MG-t", 40, 1, 0, 30), ("group", "MG-t", 40, 5, 0, 15), ("group", "MG-t", 40, 50, 0, 15),
     ("null", "none", 0, 0, 0, 15)]
)
N_BACKGROUND = 20_000
BUDGETS = (100, 1000)
SCORERS = ("iforest", "iforest_diag", "ecod", "region_rule", "region_rule_res10", "mccatch")
SEEDS_PER_SCORER = {"iforest": 5, "iforest_diag": 5}
CONTINUOUS = ("iforest", "iforest_diag", "ecod")
MARGIN, FLOOR = 0.10, 10
OWN_BOOT, OWN_SEED = 10_000, 7_300_001
BOOT_TOL = 0.03
PRIMARY = ("types", "MG-t", 40, 20, 0)

# Numbers stated in the stage 9 record (CONTINUATION.md); each is recomputed below.
STATED = {
    "primary iforest misses": 600, "primary mccatch misses": 44, "primary planted": 600,
    "primary difference (3 dp)": 0.927, "primary pairs differing": 150,
    "MG-$ iforest misses": 0, "MG-$ mccatch misses": 240, "MG-$ planted": 300, "MG-$ difference": -0.8,
    "Small-$ difference": 0.0,
    "group 1 iforest misses of 30": 30, "group 1 ecod misses of 30": 30,
    "group 1 mccatch misses of 30": 0, "group 1 region_rule misses of 30": 0,
    "primary iforest_diag rate (3 dp)": 0.107,
    "MG-t 40 jitter 10 mccatch rate (3 dp)": 0.810,
    "null region_rule top100 small-amount of 1500": 1024, "null mccatch top100 recurring of 1500": 995,
    "primary mccatch replicates with zero misses of 30": 20, "primary mccatch worst replicate misses": 10,
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def wilson(x, n, z=1.959963984540054):
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def pct_interval(values):
    return float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))


def load(run):
    d = os.path.join(PKG, "results/extension", run)
    rows = [json.loads(line) for line in open(os.path.join(d, "progress.jsonl"))]
    receipts = {}
    rdir = os.path.join(d, "receipts")
    for name in sorted(os.listdir(rdir)):
        with gzip.open(os.path.join(rdir, name)) as f:
            receipts[name] = json.load(f)
    return {"dir": d, "plan": json.load(open(os.path.join(d, "plan.json"))), "rows": rows, "receipts": receipts,
            "analysis": json.load(open(os.path.join(d, "analysis.json"))),
            "boot10k": json.load(open(os.path.join(d, "analysis-boot10k.json")))}


class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=""):
        self.items.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})

    def ok(self):
        return all(c["ok"] for c in self.items)

    def failed(self):
        return [c["name"] for c in self.items if not c["ok"]]


def hash_checks(run, ch):
    rec_path = os.path.join(PKG, "results/extension-run.json")
    if run == "eval1" and os.path.exists(rec_path):
        stated = json.load(open(rec_path))["sha256"]
        for rel, want in stated.items():
            got = sha256(os.path.join(PKG, rel))
            ch.add(f"hash {rel}", got == want, f"{got[:16]} vs recorded {want[:16]}")
    seal = json.load(open(os.path.join(PKG, "results/freeze.json")))["files"]
    drift = [rel for rel, want in seal.items() if sha256(os.path.join(PKG, rel)) != want]
    ch.add("sealed files unchanged since the seal", not drift, drift or f"{len(seal)} files match")


def expected_plan():
    out, r = [], 0
    for block, kind, size, group, jitter, n in COHORT:
        for i in range(n):
            out.append({"replicate": r, "block": block, "kind": kind, "size": size, "group": group,
                        "jitter": jitter, "cell_rep": i})
            r += 1
    return out


def cell_key(r):
    return (r["block"], r["kind"], r["size"], r["group"], r["jitter"])


def content_checks(data, ch):
    rows, plan, receipts = data["rows"], data["plan"], data["receipts"]
    exp = expected_plan()
    ch.add("plan.json cells equal PROTOCOL.md cohort", [tuple(c) for c in plan["cells"]] == COHORT,
           f"{len(plan['cells'])} cells")
    ch.add("plan.json replicate count 240", plan["n_replicates"] == len(exp) == 240, plan["n_replicates"])
    ch.add("progress rows 240", len(rows) == 240, len(rows))
    ids = [r["replicate"] for r in rows]
    ch.add("replicate ids unique and exactly 0..239", sorted(ids) == list(range(240)),
           f"{len(set(ids))} unique of {len(ids)}")
    by_id = {r["replicate"]: r for r in rows}
    bad_assign = [e["replicate"] for e in exp
                  if e["replicate"] in by_id and any(by_id[e["replicate"]].get(k) != v for k, v in e.items())]
    ch.add("every replicate sits in the cell and cell position the protocol assigns", not bad_assign,
           bad_assign[:10] or "240 of 240")
    counts = {}
    for r in rows:
        counts[cell_key(r)] = counts.get(cell_key(r), 0) + 1
    want = {c[:5]: c[5] for c in COHORT}
    ch.add("replicates per cell match the protocol", counts == want,
           {str(k): (counts.get(k), v) for k, v in want.items() if counts.get(k) != v} or "14 of 14 cells")
    types_planted = sum(r["planted"] for r in rows if r["block"] == "types")
    ch.add("types block plants 3,300 cards", types_planted == 3300, types_planted)

    viol = {"planted": [], "n_cards": [], "seeds": [], "mean": [], "bounds": [], "monotone": [],
            "composition": [], "best_rank": [], "res10": [], "null": [], "distinct": []}
    tied_identity_off = 0
    for r in rows:
        rid, p = r["replicate"], r["planted"]
        if p != r["group"]:
            viol["planted"].append(rid)
        if r["n_cards"] != N_BACKGROUND + r["group"]:
            viol["n_cards"].append(rid)
        has10 = "region_rule_res10_miss100" in r
        if has10 != (r["kind"] in ("MG-t", "Small-$")):
            viol["res10"].append(rid)
        for s in SCORERS:
            if f"{s}_miss100" not in r:
                if s != "region_rule_res10":
                    viol["seeds"].append((rid, s))
                continue
            per = {k: r[f"{s}_miss{k}_per_seed"] for k in BUDGETS}
            for k in BUDGETS:
                if len(per[k]) != SEEDS_PER_SCORER.get(s, 1):
                    viol["seeds"].append((rid, s, k))
                if not all(isinstance(v, int) and 0 <= v <= p for v in per[k]):
                    viol["bounds"].append((rid, s, k))
                if abs(r[f"{s}_miss{k}"] - sum(per[k]) / len(per[k])) > 1e-12:
                    viol["mean"].append((rid, s, k))
                hk = r[f"{s}_top{k}_honest_kinds"]
                inside = k - sum(hk)
                if len(hk) != 3 or min(hk) < 0 or not 0 <= inside <= p:
                    viol["composition"].append((rid, s, k))
                elif inside != p - per[k][0]:
                    if s in CONTINUOUS:
                        viol["composition"].append((rid, s, k))
                    else:
                        tied_identity_off += 1
                if p:
                    br = r.get(f"{s}_planted_best_rank")
                    if br is None or not 0 <= br < r["n_cards"] or ((inside > 0) != (br < k)):
                        viol["best_rank"].append((rid, s, k))
            if s in CONTINUOUS and any(b > a for a, b in zip(per[100], per[1000])):
                viol["monotone"].append((rid, s))
            nd = r[f"{s}_n_distinct_scores"]
            if not 1 <= nd <= r["n_cards"]:
                viol["distinct"].append((rid, s))
            if r["kind"] == "none" and (any(per[100]) or any(per[1000]) or f"{s}_planted_best_rank" in r):
                viol["null"].append((rid, s))
    labels = {"planted": "planted cards equal the group size", "n_cards": "cards equal 20,000 + planted",
              "seeds": "seed counts (Isolation Forest 5, others 1) and scorer presence",
              "mean": "reported miss equals the mean over seeds", "bounds": "per-seed misses are integers in [0, planted]",
              "monotone": "misses at top 1000 never exceed misses at top 100 (continuous scorers)",
              "composition": "top-k honest kinds sum to k minus planted cards inside (exact for continuous scorers)",
              "best_rank": "best planted rank agrees with top-k composition",
              "res10": "10 s resolution rule present exactly on MG-t and Small-$ replicates",
              "null": "null block has no misses and no planted ranks", "distinct": "distinct score counts in range"}
    for k, label in labels.items():
        ch.add(label, not viol[k], viol[k][:8] or "no violations")
    ch.add("info: tied scorers whose seed-0 top-k composition differs from the random tie-break count",
           True, f"{tied_identity_off} of {sum(1 for r in rows for s in ('mccatch', 'region_rule', 'region_rule_res10') if f'{s}_miss100' in r) * 2} budget checks (ties broken differently by design)")

    names = [f"mccatch-r{i:04d}.json.gz" for i in range(240)]
    ch.add("one McCatch receipt per replicate", sorted(receipts) == names, f"{len(receipts)} receipts")
    rbad = []
    for r in rows:
        rc = receipts.get(f"mccatch-r{r['replicate']:04d}.json.gz")
        if (rc is None or rc.get("status") != "ok" or rc.get("n_points") != r["n_cards"]
                or len(rc.get("scores_sha256") or "") != 64 or len(rc.get("jars", [])) != 33
                or not -0.02 <= r["seconds_mccatch"] - rc["seconds"] <= 0.1):
            rbad.append(r["replicate"])
    ch.add("receipts: status ok, point count, 33 jars, score hash, timing matches its replicate", not rbad,
           rbad[:10] or "240 of 240")


def recompute(data, ch, rng):
    rows, an, b10 = data["rows"], data["analysis"], data["boot10k"]
    cells = {}
    for r in rows:
        if r["kind"] != "none":
            cells.setdefault(cell_key(r), []).append(r)
    rep = {(c["block"], c["kind"], c["size"], c["group"], c["jitter"]): c for c in an["cells"]}
    rep10 = {(c["block"], c["kind"], c["size"], c["group"], c["jitter"]): c for c in b10["cells"]}
    ch.add("analysis.json lists the 13 planted cells", set(rep) == set(cells) and len(rep) == 13, len(rep))
    count_bad, wil_bad, boot_bad, boot_gap = [], [], [], 0.0
    recomputed_cells = {}
    for key, rs in cells.items():
        rs = sorted(rs, key=lambda x: x["replicate"])
        planted = np.array([x["planted"] for x in rs], float)
        a = rep.get(key, {})
        if a.get("replicates") != len(rs) or a.get("planted_cards") != planted.sum():
            count_bad.append((key, "replicates/planted"))
        for s in SCORERS:
            for k in BUDGETS:
                col = f"{s}_miss{k}"
                if col not in rs[0]:
                    if col in a:
                        count_bad.append((key, col, "unexpected"))
                    continue
                m = np.array([x[col] for x in rs], float)
                misses, n = float(m.sum()), float(planted.sum())
                rate = misses / n
                recomputed_cells[f"{key[1]} size {key[2]} group {key[3]} jitter {key[4]} {col}"] = [misses, n]
                got = a.get(col)
                if got is None or abs(got["misses"] - misses) > 1e-9 or abs(got["rate"] - rate) > 1e-12:
                    count_bad.append((key, col))
                    continue
                w = wilson(round(misses), int(n))
                if max(abs(w[0] - got["wilson"][0]), abs(w[1] - got["wilson"][1])) > 1e-6:
                    wil_bad.append((key, col))
                idx = rng.integers(0, len(rs), size=(OWN_BOOT, len(rs)))
                own = pct_interval(m[idx].sum(1) / planted[idx].sum(1))
                for label, src in (("2k", got["cluster_boot"]), ("10k", rep10.get(key, {}).get(col, {}).get("cluster_boot"))):
                    if src is None:
                        boot_bad.append((key, col, label, "missing"))
                        continue
                    gap = max(abs(own[0] - src[0]), abs(own[1] - src[1]))
                    boot_gap = max(boot_gap, gap)
                    if gap > BOOT_TOL:
                        boot_bad.append((key, col, label, round(gap, 4)))
    ch.add("every per-cell miss count, denominator and rate recomputed", not count_bad, count_bad[:6] or
           f"{len(recomputed_cells)} cell-scorer-budget counts match")
    ch.add("every Wilson interval recomputed (1e-6; the producer rounds z to 1.959964)", not wil_bad, wil_bad[:6] or "all match")
    ch.add(f"cluster bootstrap intervals agree with our own 10,000-resample bootstrap (within {BOOT_TOL})",
           not boot_bad, boot_bad[:6] or f"largest gap {boot_gap:.4f}")

    contrasts = {}
    for kind in ("MG-t", "MG-$", "Small-$"):
        rs = sorted(cells[("types", kind, 40, 20, 0)], key=lambda x: x["replicate"])
        pl = np.array([x["planted"] for x in rs], float)
        a = np.array([x["iforest_miss1000"] for x in rs], float)
        b = np.array([x["mccatch_miss1000"] for x in rs], float)
        diff = (a.sum() - b.sum()) / pl.sum()
        idx = rng.integers(0, len(rs), size=(OWN_BOOT, len(rs)))
        own = pct_interval((a[idx].sum(1) - b[idx].sum(1)) / pl[idx].sum(1))
        pairs = sum(1 for x in rs for s in x["iforest_miss1000_per_seed"] if s != x["mccatch_miss1000_per_seed"][0])
        if -MARGIN < own[0] and own[1] < MARGIN:
            verdict = "tie"
        elif pairs < FLOOR:
            verdict = "inconclusive"
        elif own[0] > MARGIN:
            verdict = "iforest misses more"
        elif own[1] < -MARGIN:
            verdict = "iforest misses fewer"
        else:
            verdict = "inconclusive"
        contrasts[kind] = {"replicates": len(rs), "planted": int(pl.sum()), "iforest_misses": float(a.sum()),
                           "mccatch_misses": float(b.sum()), "difference": float(diff), "own_boot_95": own,
                           "pairs_differing": pairs, "verdict": verdict,
                           "mccatch_zero_miss_replicates": int((b == 0).sum()), "mccatch_max_misses": float(b.max())}
        rk = "primary" if kind == "MG-t" else f"secondary_contrast_{kind}"
        got, got10 = an.get(rk, {}), b10["contrasts"].get(kind, {})
        ok = (got.get("replicates") == len(rs) and got.get("planted_cards") == pl.sum()
              and abs(got.get("difference", 9) - diff) < 1e-12 and got.get("replicate_seed_pairs_differing") == pairs
              and got.get("verdict", "").startswith(verdict) and got10.get("verdict", "").startswith(verdict)
              and abs(got10.get("difference", 9) - diff) < 1e-12)
        gap = max(max(abs(own[i] - got.get("cluster_boot_95", [9, 9])[i]) for i in (0, 1)),
                  max(abs(own[i] - got10.get("cluster_boot_95", [9, 9])[i]) for i in (0, 1)))
        ch.add(f"{'primary endpoint' if kind == 'MG-t' else 'secondary contrast ' + kind}: difference, pairs, verdict, interval",
               ok and gap <= BOOT_TOL,
               f"diff {diff:.4f}, own 95% [{own[0]:.3f}, {own[1]:.3f}], reported 2k {got.get('cluster_boot_95')}, "
               f"10k {got10.get('cluster_boot_95')}, pairs {pairs}, verdict {verdict}")

    null = [r for r in rows if r["kind"] == "none"]
    null_sums = {s: np.sum([r[f"{s}_top100_honest_kinds"] for r in null], 0).tolist()
                 for s in SCORERS if f"{s}_top100_honest_kinds" in null[0]}
    ch.add("null block top-100 honest kinds recomputed",
           all(an["null"].get(s, {}).get("top100_honest_kinds_sum") == v for s, v in null_sums.items())
           and set(an["null"]) == set(null_sums), null_sums)

    def cell_rate(key, col):
        rs = cells[key]
        return sum(x[col] for x in rs) / sum(x["planted"] for x in rs), sum(x[col] for x in rs)

    pm = contrasts["MG-t"]
    got = {
        "primary iforest misses": pm["iforest_misses"], "primary mccatch misses": pm["mccatch_misses"],
        "primary planted": pm["planted"], "primary difference (3 dp)": round(pm["difference"], 3),
        "primary pairs differing": pm["pairs_differing"],
        "MG-$ iforest misses": contrasts["MG-$"]["iforest_misses"], "MG-$ mccatch misses": contrasts["MG-$"]["mccatch_misses"],
        "MG-$ planted": contrasts["MG-$"]["planted"], "MG-$ difference": round(contrasts["MG-$"]["difference"], 6),
        "Small-$ difference": round(contrasts["Small-$"]["difference"], 6),
        "group 1 iforest misses of 30": cell_rate(("group", "MG-t", 40, 1, 0), "iforest_miss1000")[1],
        "group 1 ecod misses of 30": cell_rate(("group", "MG-t", 40, 1, 0), "ecod_miss1000")[1],
        "group 1 mccatch misses of 30": cell_rate(("group", "MG-t", 40, 1, 0), "mccatch_miss1000")[1],
        "group 1 region_rule misses of 30": cell_rate(("group", "MG-t", 40, 1, 0), "region_rule_miss1000")[1],
        "primary iforest_diag rate (3 dp)": round(cell_rate(PRIMARY, "iforest_diag_miss1000")[0], 3),
        "MG-t 40 jitter 10 mccatch rate (3 dp)": round(cell_rate(("types", "MG-t", 40, 20, 10), "mccatch_miss1000")[0], 3),
        "null region_rule top100 small-amount of 1500": null_sums["region_rule"][2],
        "null mccatch top100 recurring of 1500": null_sums["mccatch"][1],
        "primary mccatch replicates with zero misses of 30": pm["mccatch_zero_miss_replicates"],
        "primary mccatch worst replicate misses": pm["mccatch_max_misses"],
    }
    wrong = {k: (got[k], v) for k, v in STATED.items() if abs(got[k] - v) > 1e-9}
    ch.add(f"{len(STATED)} numbers stated in the stage record recomputed", not wrong, wrong or f"{len(STATED)} of {len(STATED)} match")
    return {"primary_endpoint": pm["difference"], "primary_own_boot_95": pm["own_boot_95"],
            "contrasts": contrasts, "null_top100_honest_kinds": null_sums, "stated_numbers": got,
            "cells_misses_over_planted": recomputed_cells}


def run_all(data, run, with_hashes, seed=OWN_SEED):
    ch = Checks()
    if with_hashes:
        hash_checks(run, ch)
    content_checks(data, ch)
    try:
        rec = recompute(data, ch, np.random.default_rng(seed))
    except Exception as exc:
        ch.add("recomputation completed", False, repr(exc))
        rec = None
    return ch, rec


def corruptions(clean):
    rows = clean["rows"]
    prim = sorted([r for r in rows if cell_key(r) == PRIMARY], key=lambda x: x["replicate"])
    rnd = random.Random(11)

    def mutate(fn):
        d = copy.deepcopy(clean)
        fn(d)
        return d

    def reorder(d):
        moved = sorted([r for r in d["rows"] if cell_key(r) in (PRIMARY, ("types", "MG-$", 40, 20, 0))],
                       key=lambda x: x["replicate"])
        keys = [k for k in moved[0] if k.split("_miss")[0].split("_top")[0].split("_n_distinct")[0].split("_planted")[0] in SCORERS
                and k in moved[-1]]
        vals = [{k: r[k] for k in keys} for r in moved]
        for r, v in zip(moved, vals[1:] + vals[:1]):
            r.update(v)

    def score_change(d):
        r = next(x for x in d["rows"] if x["replicate"] == prim[0]["replicate"])
        r["mccatch_miss1000_per_seed"] = [min(r["planted"], r["mccatch_miss1000_per_seed"][0] + 1)]
        r["mccatch_miss1000"] = float(r["mccatch_miss1000_per_seed"][0])

    def score_swap_across_cells(d):
        a = next(x for x in d["rows"] if cell_key(x) == PRIMARY and x["mccatch_miss1000"] == 0)
        b = next(x for x in d["rows"] if cell_key(x) == ("types", "MG-$", 40, 20, 0) and x["mccatch_miss1000"] == 20)
        for k in [k for k in a if k.startswith("mccatch_")]:
            a[k], b[k] = b[k], a[k]

    def membership_move(d):
        r = next(x for x in d["rows"] if x["replicate"] == prim[-1]["replicate"])
        r["jitter"] = 10

    def membership_drop(d):
        d["rows"] = [x for x in d["rows"] if x["replicate"] != prim[3]["replicate"]]

    def membership_duplicate(d):
        d["rows"].append(copy.deepcopy(next(x for x in d["rows"] if x["replicate"] == prim[5]["replicate"])))

    def label_flip(d):
        r = next(x for x in d["rows"] if x["replicate"] == prim[7]["replicate"])
        r["planted"] -= 1
        for s in SCORERS:
            for k in BUDGETS:
                col = f"{s}_miss{k}_per_seed"
                if col in r:
                    r[col] = [max(0, v - 1) for v in r[col]]
                    r[f"{s}_miss{k}"] = sum(r[col]) / len(r[col])

    def kind_flip(d):
        r = next(x for x in d["rows"] if x["block"] == "types" and x["kind"] == "Small-$")
        r["kind"] = "MG-$"

    def analysis_endpoint(d):
        d["analysis"]["primary"]["difference"] += 0.01

    def analysis_cell_count(d):
        c = next(c for c in d["analysis"]["cells"] if c["kind"] == "MG-$")
        c["mccatch_miss1000"]["misses"] -= 1

    def receipt_status(d):
        name = f"mccatch-r{rnd.randrange(240):04d}.json.gz"
        d["receipts"][name]["status"] = "error"

    def receipt_missing(d):
        d["receipts"].pop("mccatch-r0100.json.gz")

    tests = [("reorder: scorer outputs shifted by one replicate across the primary and MG-$ cells", reorder),
             ("score change: one McCatch top-1000 miss added in a primary replicate", score_change),
             ("score swap: McCatch outputs exchanged between a primary and an MG-$ replicate", score_swap_across_cells),
             ("membership change: a primary replicate relabelled jitter 10", membership_move),
             ("membership change: one primary replicate dropped", membership_drop),
             ("membership change: one primary replicate duplicated", membership_duplicate),
             ("label flip: one planted card relabelled honest", label_flip),
             ("label flip: a Small-$ replicate relabelled MG-$", kind_flip),
             ("reported endpoint shifted by 0.01 in analysis.json", analysis_endpoint),
             ("reported MG-$ McCatch miss count lowered by one in analysis.json", analysis_cell_count),
             ("a McCatch receipt marked as failed", receipt_status),
             ("a McCatch receipt removed", receipt_missing)]
    out = []
    for name, fn in tests:
        ch, _ = run_all(mutate(fn), None, with_hashes=False, seed=OWN_SEED + 1)
        out.append({"name": name, "rejected": not ch.ok(), "failed_checks": ch.failed()[:6],
                    "rejected_by": "content checks (hashes off)"})
    return out


def main(run, record):
    out_path = os.path.join(PKG, "results", f"{record}-validation.json")
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {out_path}")
    data = load(run)
    ch, rec = run_all(data, run, with_hashes=True)
    ctl, _ = run_all(copy.deepcopy(data), None, with_hashes=False, seed=OWN_SEED + 1)
    ch.add("control: the unmodified data passes the content checks used for corruption tests", ctl.ok(), ctl.failed())
    corr = corruptions(data)
    ch.add("every planted corruption rejected", all(c["rejected"] for c in corr),
           f"{sum(c['rejected'] for c in corr)} of {len(corr)}")
    rel = lambda p: os.path.relpath(p, PKG)
    inputs = {rel(os.path.join(data["dir"], n)): sha256(os.path.join(data["dir"], n))
              for n in ("plan.json", "progress.jsonl", "analysis.json", "analysis-boot10k.json")}
    inputs[rel(os.path.join(data["dir"], "receipts"))] = hashlib.sha256(
        b"".join(open(os.path.join(data["dir"], "receipts", n), "rb").read() for n in sorted(data["receipts"]))).hexdigest()
    result = {"validator": "validate/validate_extension.py", "label": "separately implemented local validation",
              "run": run, "inputs": inputs, "passed": ch.ok(), "checks": ch.items, "corruption_tests": corr,
              "recomputed": rec, "imports": "json, gzip, hashlib, math, random, numpy only; no package module",
              "own_bootstrap": {"resamples": OWN_BOOT, "seed": OWN_SEED, "tolerance_vs_reported": BOOT_TOL},
              "limits": "progress.jsonl holds per-replicate miss counts, not per-card scores (receipts keep only a "
                        "sha256 of each McCatch score vector), so ranks and tie-breaks cannot be recomputed from the "
                        "stored outputs; the clean rerun regenerates them and compares the score hashes."}
    with open(out_path, "x") as f:
        json.dump(result, f, indent=1)
    print(f"passed={ch.ok()} checks={len(ch.items)} failed={ch.failed()} corruptions rejected="
          f"{sum(c['rejected'] for c in corr)}/{len(corr)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
